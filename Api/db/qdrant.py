from qdrant_client import AsyncQdrantClient
from config import settings

_client: AsyncQdrantClient | None = None


def init_client() -> None:
    global _client
    _client = AsyncQdrantClient(
        host=settings.qdrant_host,
        port=settings.qdrant_port,
    )


async def close_client() -> None:
    global _client
    if _client:
        await _client.close()
        _client = None


def get_client() -> AsyncQdrantClient:
    if _client is None:
        raise RuntimeError("Qdrant client not initialized")
    return _client
