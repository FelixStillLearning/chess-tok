from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.analyze import router as analyze_router
from app.api.feed import router as feed_router
from app.api.import_game import router as import_router
from app.core.config import config
from app.services.analyzer import evaluator
from app.services.feed_service import feed_service
from app.services.import_jobs import ImportJobManager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    evaluator.start()
    app.state.imports = ImportJobManager()
    try:
        feed_service.load()
        yield
    finally:
        app.state.imports.close()
        evaluator.close()


app = FastAPI(
    title="ChessTok API",
    description="TikTok-style Chess Feed & Stockfish Game Analysis Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def local_requests(request: Request, call_next: RequestResponseEndpoint) -> Response:
    origin = request.headers.get("origin")
    if origin and origin not in {str(request.base_url).rstrip("/"), "http://localhost:5173", "http://127.0.0.1:5173"}:
        return JSONResponse({"detail": "Only local requests are allowed."}, status_code=403)
    return await call_next(request)


# Include routers
app.include_router(feed_router)
app.include_router(analyze_router)
app.include_router(import_router)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    return {
        "status": "healthy",
        "app": "ChessTok API",
        "stockfish_path": evaluator.engine_path,
        "engine_active": evaluator.is_available,
        "feed_count": len(feed_service.get_feed()),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=config.host, port=config.port, reload=True)
