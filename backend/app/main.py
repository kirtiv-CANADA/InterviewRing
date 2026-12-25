"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import jobs
from app.config import get_settings
from app.telephony import twilio_webhook, websocket_handler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info("Starting %s (%s)", settings.app_name, settings.environment)
    yield
    logger.info("Shutting down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    @app.get("/health")
    async def health():
        return {"status": "ok", "app": settings.app_name}

    app.include_router(jobs.router)
    app.include_router(twilio_webhook.router)
    app.include_router(websocket_handler.router)
    return app


app = create_app()
