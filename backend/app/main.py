"""
TeluGuard API - Main Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from .config import settings
from .routers import query, admin
from .models.schemas import HealthResponse
from .services.rag_service import RAGService

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description="🛡️ TeluGuard - Trustworthy AI for Telugu Government Schemes",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(query.router)
app.include_router(admin.router)


@app.get("/", tags=["Root"])
async def root():
    return {"message": "🛡️ Welcome to TeluGuard API", "docs": "/docs"}


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    try:
        rag_service = RAGService()
        services = await rag_service.check_services_health()
        return HealthResponse(status="healthy", version=settings.APP_VERSION, services=services)
    except Exception as e:
        return HealthResponse(status="unhealthy", version=settings.APP_VERSION, services={"error": str(e)})


@app.on_event("startup")
async def startup_event():
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
