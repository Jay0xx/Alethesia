import hashlib
import logging

try:
    import redis
    from redis.exceptions import RedisError
    HAS_REDIS = True
except ImportError:
    redis = None
    RedisError = Exception
    HAS_REDIS = False

from app.core.config import settings
from app.models.verification import VerifyResponse

logger = logging.getLogger("alethesia.cache")


def generate_cache_key(claim: str, context: str | None = None) -> str:
    """Generate a deterministic SHA256 cache key from a claim and optional context."""
    normalized_claim = claim.strip().lower()
    normalized_context = context.strip().lower() if context else ""
    raw_key = f"{normalized_claim}||{normalized_context}"
    digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    return f"alethesia:verify:{digest}"


def get_redis_client():
    """Create a Redis client instance. Returns None if connection creation fails or redis module missing."""
    if not HAS_REDIS or redis is None:
        logger.debug("Redis library not installed in environment. Skipping cache.")
        return None

    redis_url = settings.REDIS_URL
    if not redis_url:
        return None

    # Handle Upstash / HTTP URL scheme normalization automatically
    if redis_url.startswith("http://"):
        redis_url = "redis://" + redis_url[7:]
    elif redis_url.startswith("https://"):
        redis_url = "rediss://" + redis_url[8:]

    try:
        return redis.from_url(
            redis_url,
            decode_responses=True,
            socket_timeout=1.5,
            socket_connect_timeout=1.5,
        )
    except Exception as e:
        logger.warning(f"Failed to initialize Redis client: {e}")
        return None


def get_cached_verification(claim: str, context: str | None = None) -> VerifyResponse | None:
    """Retrieve cached VerifyResponse from Redis. Returns None on cache miss or Redis failure."""
    cache_key = generate_cache_key(claim, context)
    client = get_redis_client()
    if not client:
        return None

    try:
        cached_json = client.get(cache_key)
        if not cached_json:
            logger.info(f"Cache MISS for key: {cache_key[:30]}...")
            return None

        logger.info(f"Cache HIT for key: {cache_key[:30]}...")
        return VerifyResponse.model_validate_json(cached_json)
    except (RedisError, Exception) as e:
        logger.warning(f"Redis get operation failed gracefully: {e}")
        return None


def set_cached_verification(claim: str, response: VerifyResponse, context: str | None = None, ttl: int = 86400) -> bool:
    """Store VerifyResponse JSON in Redis with specified TTL (default 24h). Returns True if cached successfully."""
    cache_key = generate_cache_key(claim, context)
    client = get_redis_client()
    if not client:
        return False

    try:
        response_json = response.model_dump_json()
        client.set(cache_key, response_json, ex=ttl)
        logger.info(f"Cached verification response under key: {cache_key[:30]}... (TTL={ttl}s)")
        return True
    except (RedisError, Exception) as e:
        logger.warning(f"Redis set operation failed gracefully: {e}")
        return False
