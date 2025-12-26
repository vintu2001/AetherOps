"""
Health Check API Routes
"""

from datetime import datetime
from fastapi import APIRouter
from app.schemas.schemas import HealthCheck
from app.core.config import settings

router = APIRouter()


@router.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint"""
    return HealthCheck(
        status="healthy",
        version=settings.app_version,
        timestamp=datetime.utcnow(),
        services={
            "api": "operational",
            "database": "operational",
            "llm": "operational",
            "mcp": "operational"
        }
    )
