from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.analyze import router as analyze_router
from app.api.feed import router as feed_router
from app.api.import_game import router as import_router
from app.core.config import config
from app.services.analyzer import evaluator
from app.services.feed_service import feed_service


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    evaluator.start()
    feed_service.load()
    # Startup: Stockfish evaluator & initial reels are initialized
    print(f"🚀 ChessTok Backend initialized! Stockfish: {evaluator.engine_path}")
    yield
    # Shutdown
    evaluator.close()
    print("👋 ChessTok Engine closed.")


app = FastAPI(
    title="ChessTok API",
    description="TikTok-style Chess Feed & Stockfish Game Analysis Engine",
    version="1.0.0",
    lifespan=lifespan,
)

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
        "engine_active": evaluator._engine is not None,
        "feed_count": len(feed_service.get_feed()),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=config.host, port=config.port, reload=True)
