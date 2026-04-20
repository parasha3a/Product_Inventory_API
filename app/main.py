import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, get_engine
from app.routers import categories, products

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=get_engine())
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.api_title,
        version=settings.api_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    @app.get("/health", tags=["service"])
    def health() -> dict[str, str]:
        """Проверка работы сервиса без API-ключа."""
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        """Корень перенаправляет на интерактивную документацию OpenAPI."""
        return RedirectResponse(url="/docs")

    app.include_router(categories.router, prefix="/api/v1")
    app.include_router(products.router, prefix="/api/v1")

    static_dir = Path(__file__).resolve().parent.parent / "static"
    if static_dir.is_dir():
        app.mount("/ui", StaticFiles(directory=str(static_dir), html=True), name="ui")

    @app.exception_handler(RequestValidationError)
    async def validation_errors(_, exc: RequestValidationError) -> JSONResponse:
        """Невалидное тело/параметры — 400 с понятным текстом (требование задания)."""
        errors = exc.errors()
        parts = [f"{e.get('loc')}: {e.get('msg')}" for e in errors]
        return JSONResponse(
            status_code=400,
            content={"detail": "; ".join(parts) if parts else "Ошибка валидации"},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception(_: object, exc: Exception) -> JSONResponse:
        """Не перехватывает HTTPException/RequestValidationError — для них сработают более специфичные обработчики."""
        logger.exception("Необработанная ошибка")
        return JSONResponse(
            status_code=500,
            content={"detail": "Внутренняя ошибка сервера"},
        )

    return app


app = create_app()
