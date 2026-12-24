"""Optional --ine-mcp adapter compatible with es-ine/mcp JSON-RPC 2.0 servers."""

from __future__ import annotations

import json
import shlex
import subprocess
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Final
from urllib.parse import urlparse

import httpx

from src.domain.exceptions import IngestionError, ValidationError
from src.domain.models import MarketIndicator, SourceMetadata
from src.domain.sources import (
    DataSource,
    TaxonomyScope,
    validate_official_https_url,
)
from src.ingestion.ine_api import (
    INE_EPA_OCCUPATION_TABLE_ID,
    INE_PORTAL_URL_TEMPLATE,
    parse_ine_epa_payload,
    resolve_ine_taxonomy,
)
from src.ingestion.manifest import ManifestManager

MCP_TOOL_TABLE_DATA: Final[str] = "ine_select_multiple_table_data"
_LOOPBACK_HOSTS: Final[frozenset[str]] = frozenset({"127.0.0.1", "localhost", "::1"})
_SHELL_META_TOKENS: Final[tuple[str, ...]] = (";", "|", "&", "`", "$(", ">", "<", "\n", "\r")

RpcCaller = Callable[[str, Mapping[str, object]], Mapping[str, object]]


def _validate_mcp_command(command: str) -> tuple[str, ...]:
    """Validate a local stdio MCP command against shell-injection and traversal vectors."""
    cleaned = command.strip()
    if not cleaned:
        raise ValidationError("INE MCP stdio command must not be empty.")
    for token in _SHELL_META_TOKENS:
        if token in cleaned:
            raise ValidationError(
                f"INE MCP stdio command contains disallowed shell metacharacter '{token}'."
            )
    try:
        args = shlex.split(cleaned)
    except ValueError as exc:
        raise ValidationError(f"INE MCP stdio command could not be parsed: {exc}") from exc
    if not args or not args[0].strip():
        raise ValidationError("INE MCP stdio command must specify an executable.")
    executable = args[0]
    if ".." in Path(executable).parts:
        raise ValidationError(
            f"INE MCP stdio executable must not contain path traversal ('..'): '{executable}'."
        )
    return tuple(args)


def _validate_mcp_url(url: str) -> str:
    """Allow HTTPS URLs or local loopback HTTP URLs for Streamable HTTP MCP endpoints."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    if parsed.username is not None or parsed.password is not None:
        raise ValidationError("MCP URL must not embed user credentials.")
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValidationError(f"MCP URL has an invalid port: '{cleaned}'.") from exc
    if scheme == "https" and host:
        return cleaned
    if scheme == "http" and host in _LOOPBACK_HOSTS:
        return cleaned
    raise ValidationError(
        f"MCP URL must use HTTPS or loopback HTTP (127.0.0.1/localhost), got '{cleaned}'."
    )


def _extract_tool_payload(rpc_response: Mapping[str, object]) -> dict[str, object]:
    """Unwrap a JSON-RPC 2.0 tool response from es-ine/mcp and check error fields."""
    if "error" in rpc_response and rpc_response["error"] is not None:
        raise IngestionError(f"INE MCP JSON-RPC error: {rpc_response['error']}")

    result = rpc_response.get("result")
    if not isinstance(result, Mapping):
        raise IngestionError("INE MCP response missing valid 'result' object.")

    if result.get("isError"):
        raise IngestionError(f"INE MCP tool returned error: {result}")

    content = result.get("content")
    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, Mapping) and isinstance(first.get("text"), str):
            try:
                parsed: object = json.loads(first["text"])
            except json.JSONDecodeError as exc:
                raise IngestionError(f"INE MCP tool returned invalid JSON text: {exc}") from exc
            if isinstance(parsed, dict):
                if parsed.get("error"):
                    raise IngestionError(
                        f"INE MCP error ({parsed.get('status', 'error')}): {parsed['error']}"
                    )
                return parsed
            raise IngestionError("INE MCP tool JSON text must decode to an object.")

    if isinstance(result.get("structuredContent"), dict):
        structured = dict(result["structuredContent"])
        if structured.get("error"):
            raise IngestionError(f"INE MCP error: {structured['error']}")
        return structured

    raise IngestionError("INE MCP response did not contain parsable JSON tool content.")


def _extract_table_series_and_url(
    tool_payload: Mapping[str, object],
    table_id: str,
) -> tuple[list[object], str]:
    """Extract INE Tempus3 series list and verified official URL from MCP tool payload."""
    official_url = INE_PORTAL_URL_TEMPLATE.format(table_id=table_id)
    results = tool_payload.get("results")
    if isinstance(results, list) and results:
        first = results[0]
        if isinstance(first, Mapping):
            if first.get("error"):
                raise IngestionError(f"INE MCP table '{table_id}' error: {first.get('error')}")
            source_obj = first.get("source")
            if isinstance(source_obj, Mapping):
                candidate_url = source_obj.get("url") or source_obj.get("table_url")
                if isinstance(candidate_url, str) and candidate_url.startswith("https://"):
                    official_url = validate_official_https_url(candidate_url)
            data = first.get("data")
            if isinstance(data, list):
                return data, official_url

    direct_data = tool_payload.get("data")
    if isinstance(direct_data, list):
        return direct_data, official_url

    raise IngestionError(
        f"INE MCP payload for table '{table_id}' did not include a 'data' series list."
    )


class IneMcpClient:
    """Adapter speaking JSON-RPC 2.0 to an es-ine/mcp server over Streamable HTTP or stdio."""

    def __init__(
        self,
        *,
        mcp_url: str | None = None,
        mcp_command: str = "uvx ine-mcp",
        transport: httpx.BaseTransport | None = None,
        rpc_caller: RpcCaller | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._mcp_url = _validate_mcp_url(mcp_url) if mcp_url else None
        self._mcp_command = mcp_command.strip()
        if self._mcp_url is None and rpc_caller is None:
            _validate_mcp_command(self._mcp_command)
        self._transport = transport
        self._rpc_caller = rpc_caller
        self._timeout = timeout

    def _call_http(self, method: str, params: Mapping[str, object]) -> Mapping[str, object]:
        assert self._mcp_url is not None
        request_body = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": dict(params),
        }
        try:
            with httpx.Client(transport=self._transport, timeout=self._timeout) as client:
                response = client.post(
                    self._mcp_url,
                    json=request_body,
                    headers={"Content-Type": "application/json", "Accept": "application/json"},
                )
        except httpx.TransportError as exc:
            raise IngestionError(f"Failed to reach INE MCP HTTP endpoint: {exc}") from exc

        if response.status_code >= 400:
            raise IngestionError(f"INE MCP HTTP endpoint returned status {response.status_code}.")
        try:
            decoded: object = response.json()
        except json.JSONDecodeError as exc:
            raise IngestionError(f"Invalid JSON from INE MCP HTTP endpoint: {exc}") from exc
        if not isinstance(decoded, Mapping):
            raise IngestionError("INE MCP HTTP response must be a JSON object.")
        return decoded

    def _call_stdio(self, method: str, params: Mapping[str, object]) -> Mapping[str, object]:
        args = list(_validate_mcp_command(self._mcp_command))
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "spanish-it-market", "version": "1.0"},
                },
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": method, "params": dict(params)},
        ]
        stdin_payload = "\n".join(json.dumps(msg) for msg in messages) + "\n"
        try:
            proc = subprocess.run(
                args,
                input=stdin_payload,
                capture_output=True,
                text=True,
                timeout=self._timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise IngestionError(
                f"Failed to execute INE MCP stdio command '{args[0]}': {exc}"
            ) from exc

        for line in proc.stdout.splitlines():
            line_clean = line.strip()
            if not line_clean:
                continue
            try:
                parsed: object = json.loads(line_clean)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, Mapping) and parsed.get("id") == 2:
                return parsed

        raise IngestionError(
            f"INE MCP stdio process did not return JSON-RPC response for id=2 "
            f"(exit={proc.returncode})."
        )

    def _invoke_tool(self, tool_name: str, arguments: Mapping[str, object]) -> dict[str, object]:
        params: dict[str, object] = {"name": tool_name, "arguments": dict(arguments)}
        if self._rpc_caller is not None:
            rpc_response = self._rpc_caller("tools/call", params)
        elif self._mcp_url is not None:
            rpc_response = self._call_http("tools/call", params)
        else:
            rpc_response = self._call_stdio("tools/call", params)
        return _extract_tool_payload(rpc_response)

    def fetch_table(
        self,
        input_dir: Path,
        table_id: str = INE_EPA_OCCUPATION_TABLE_ID,
        window_years: int = 5,
        tv_filters: Sequence[str] = (),
        taxonomy: TaxonomyScope | None = None,
    ) -> tuple[SourceMetadata, list[MarketIndicator]]:
        """Invoke es-ine/mcp `ine_select_multiple_table_data` and persist raw response."""
        resolved_taxonomy = resolve_ine_taxonomy(table_id, taxonomy)
        scope_label = (
            "EPA ICT occupations CNO-11"
            if resolved_taxonomy is TaxonomyScope.ICT_SPECIALISTS_ISCO
            else "EPA IT sector"
        )
        arguments: dict[str, object] = {
            "requests": [
                {
                    "table_id": table_id,
                    "tv": list(tv_filters),
                    "nult": max(window_years, 1) * 4 + 4,
                }
            ],
            "det": 2,
            "tip": "AM",
        }
        tool_payload = self._invoke_tool(MCP_TOOL_TABLE_DATA, arguments)
        raw_bytes = (json.dumps(tool_payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        series_list, official_url = _extract_table_series_and_url(tool_payload, table_id)

        api_ref = self._mcp_url if self._mcp_url is not None else f"stdio://{self._mcp_command}"
        manifest = ManifestManager(input_dir)
        metadata = manifest.write_snapshot(
            source=DataSource.INE,
            filename=f"ine_mcp_table_{table_id}.json",
            raw_bytes=raw_bytes,
            dataset_id=table_id,
            title=f"INE MCP table {table_id} ({scope_label})",
            taxonomy=resolved_taxonomy,
            official_url=official_url,
            api_url=api_ref,
            retrieved_at=datetime.now(UTC),
            http_status=200 if self._mcp_url is not None else None,
            transport="ine-mcp",
        )
        normalized_bytes = json.dumps(series_list, ensure_ascii=False).encode("utf-8")
        indicators = parse_ine_epa_payload(normalized_bytes, metadata, window_years=window_years)
        return metadata, indicators
