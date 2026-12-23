"""Official data ingestion clients and cryptographic provenance manifest."""

from src.ingestion.eurostat import EurostatClient, decode_jsonstat_cube
from src.ingestion.http import OfficialHttpClient, RawHttpPayload
from src.ingestion.ine_api import IneApiClient, parse_ine_epa_payload
from src.ingestion.ine_mcp import IneMcpClient
from src.ingestion.manifest import ManifestManager, compute_sha256
from src.ingestion.sepe import SepeClient

__all__ = [
    "EurostatClient",
    "IneApiClient",
    "IneMcpClient",
    "ManifestManager",
    "OfficialHttpClient",
    "RawHttpPayload",
    "SepeClient",
    "compute_sha256",
    "decode_jsonstat_cube",
    "parse_ine_epa_payload",
]
