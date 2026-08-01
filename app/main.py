import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.v1.endpoints.verify import router as verify_router
from app.api.v1.router import api_router
from app.core.config import settings

logger = logging.getLogger("alethesia.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI application lifespan manager for startup diagnostic checks."""
    logger.info(f"Starting {settings.APP_NAME} service in {settings.ENVIRONMENT} mode...")

    # Startup Diagnostic Checks
    if settings.GROQ_API_KEY:
        logger.info(f"[Startup Diagnostic] Groq API configured with model '{settings.GROQ_MODEL}'")
    else:
        logger.warning("[Startup Diagnostic] GROQ_API_KEY is not configured! LLM verification will fallback.")

    if settings.TAVILY_API_KEY:
        logger.info("[Startup Diagnostic] Tavily web retrieval API configured.")
    else:
        logger.warning("[Startup Diagnostic] TAVILY_API_KEY is not configured. Web retrieval will fallback.")

    if settings.REDIS_URL:
        logger.info(f"[Startup Diagnostic] Redis cache configured: {settings.REDIS_URL[:25]}...")

    logger.info(f"{settings.APP_NAME} service startup diagnostics complete. Ready to serve requests.")

    yield

    logger.info(f"Shutting down {settings.APP_NAME} service...")


app = FastAPI(
    title=settings.APP_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)


@app.get("/health", tags=["Health"])
async def health_check():
    """Basic health check endpoint returning system status."""
    return {"status": "ok"}


# Register verify router at root level (/verify) as well as under versioned prefix (/api/v1/verify)
app.include_router(verify_router)
app.include_router(api_router, prefix=settings.API_V1_STR)
