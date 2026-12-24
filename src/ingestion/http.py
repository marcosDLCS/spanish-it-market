"""HTTPS-only, allowlisted HTTP client with bounded retries for official sources."""

from __future__ import annotations

import ssl
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from types import TracebackType
from urllib.parse import urljoin

import httpx

try:
    import certifi
except ImportError:  # pragma: no cover - certifi is a transitive dependency of httpx
    certifi = None  # type: ignore[assignment]

from src.domain.exceptions import IngestionError
from src.domain.sources import validate_official_https_url

DEFAULT_TIMEOUT = httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0)
RETRYABLE_STATUSES: frozenset[int] = frozenset({429, 502, 503, 504})
MAX_REDIRECTS: int = 5
MAX_RETRY_AFTER_SECONDS: float = 10.0

QueryParams = Mapping[str, str | int] | Sequence[tuple[str, str | int]] | None


@dataclass(frozen=True)
class RawHttpPayload:
    """Unaltered raw HTTP response bytes captured with UTC retrieval timestamp."""

    url: str
    status_code: int
    content: bytes
    content_type: str
    retrieved_at: datetime


def _parse_retry_after(header_value: str | None) -> float | None:
    """Parse numeric Retry-After header bounded to MAX_RETRY_AFTER_SECONDS."""
    if not header_value:
        return None
    try:
        delay = float(header_value.strip())
    except ValueError:
        return None
    if delay < 0:
        return None
    return min(delay, MAX_RETRY_AFTER_SECONDS)


class OfficialHttpClient:
    """Synchronous HTTPX wrapper enforcing official HTTPS allowlisting and retries."""

    def __init__(
        self,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout: httpx.Timeout = DEFAULT_TIMEOUT,
        max_retries: int = 3,
        backoff_base: float = 0.5,
        sleep_fn: Callable[[float], None] = time.sleep,
        user_agent: str = "spanish-it-market/sim (official-open-data-client)",
    ) -> None:
        self._transport = transport
        self._timeout = timeout
        self._max_retries = max(0, max_retries)
        self._backoff_base = max(0.0, backoff_base)
        self._sleep_fn = sleep_fn
        self._user_agent = user_agent
        self._client_lock = threading.Lock()
        self._shared_client: httpx.Client | None = None
        self._context_depth = 0

    def __enter__(self) -> OfficialHttpClient:
        with self._client_lock:
            self._context_depth += 1
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        with self._client_lock:
            self._context_depth = max(0, self._context_depth - 1)
            if self._context_depth == 0 and self._shared_client is not None:
                self._shared_client.close()
                self._shared_client = None

    def close(self) -> None:
        """Close the shared underlying httpx.Client if currently open."""
        with self._client_lock:
            self._context_depth = 0
            if self._shared_client is not None:
                self._shared_client.close()
                self._shared_client = None

    def _build_client(self) -> httpx.Client:
        verify: bool | ssl.SSLContext = True
        if self._transport is None and certifi is not None:
            verify = ssl.create_default_context(cafile=certifi.where())
        return httpx.Client(
            transport=self._transport,
            timeout=self._timeout,
            verify=verify,
            follow_redirects=False,
            headers={"User-Agent": self._user_agent, "Accept": "application/json, text/csv, */*"},
        )

    def _get_with_client(
        self,
        client: httpx.Client,
        url: str,
        params: QueryParams = None,
        headers: Mapping[str, str] | None = None,
    ) -> RawHttpPayload:
        validated_url = validate_official_https_url(url)
        current_url = validated_url
        current_params = params

        redirects_followed = 0
        while True:
            response = self._request_with_retries(
                client, current_url, current_params, headers=headers
            )
            if response.is_redirect:
                location = response.headers.get("location")
                if not location:
                    raise IngestionError(
                        f"Redirect response ({response.status_code}) missing Location header "
                        f"from {response.request.url}."
                    )
                redirects_followed += 1
                if redirects_followed > MAX_REDIRECTS:
                    raise IngestionError(
                        f"Exceeded maximum redirects ({MAX_REDIRECTS}) fetching {validated_url}."
                    )
                next_url = urljoin(str(response.request.url), location)
                current_url = validate_official_https_url(next_url)
                current_params = None
                continue

            if response.status_code >= 400:
                raise IngestionError(
                    f"Official source returned HTTP {response.status_code} for "
                    f"{response.request.url}."
                )

            return RawHttpPayload(
                url=str(response.request.url),
                status_code=response.status_code,
                content=response.content,
                content_type=response.headers.get("content-type", ""),
                retrieved_at=datetime.now(UTC),
            )

    def get(
        self,
        url: str,
        params: QueryParams = None,
        headers: Mapping[str, str] | None = None,
    ) -> RawHttpPayload:
        """Perform an allowlisted HTTPS GET request, reusing pooled client when in context."""
        with self._client_lock:
            if self._context_depth > 0:
                if self._shared_client is None:
                    self._shared_client = self._build_client()
                shared = self._shared_client
            else:
                shared = None
        if shared is not None:
            return self._get_with_client(shared, url, params=params, headers=headers)
        with self._build_client() as client:
            return self._get_with_client(client, url, params=params, headers=headers)

    def _request_with_retries(
        self,
        client: httpx.Client,
        url: str,
        params: QueryParams,
        headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = client.get(url, params=params, headers=headers)
            except httpx.TransportError as exc:
                last_error = exc
                if attempt >= self._max_retries:
                    raise IngestionError(
                        f"Network error contacting official source '{url}': {exc}"
                    ) from exc
                self._sleep_fn(self._backoff_base * (2**attempt))
                continue

            if response.status_code in RETRYABLE_STATUSES and attempt < self._max_retries:
                retry_after = _parse_retry_after(response.headers.get("retry-after"))
                delay = (
                    retry_after if retry_after is not None else self._backoff_base * (2**attempt)
                )
                self._sleep_fn(delay)
                continue

            return response

        raise IngestionError(f"Failed to fetch '{url}' after retries: {last_error}")
