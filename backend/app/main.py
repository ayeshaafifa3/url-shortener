from fastapi import FastAPI

from app.routes.health import router as health_router
from app.routes.redirects import router as redirects_router
from app.routes.urls import router as urls_router
from app.routes.analytics import router as analytics_router


def create_app() -> FastAPI:
    application = FastAPI(
        title="URL Shortener API",
        description="A REST API for creating and managing shortened URLs.",
        version="0.1.0",
    )
    application.include_router(health_router)
    application.include_router(urls_router)
    application.include_router(redirects_router)
    application.include_router(analytics_router)
    return application


app = create_app()
