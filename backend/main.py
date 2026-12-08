
import os
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


# ==========================================
# 1. CONFIGURE PROJECT PATH
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ==========================================
# 2. IMPORT ROUTERS
# ==========================================

# TV4: Random Challenge, Scheduler, Search History
from backend.routes.random_challenge import router as random_challenge_router
from backend.routes.search_history import router as search_history_router
from backend.routes.scheduler import router as scheduler_router

# Module chung: Places, Input
from backend.routes.places import router as places_router
from backend.routes.input import router as input_router

# TV Food: Foods, Restaurants
from backend.routes.restaurants import router as restaurants_router
from backend.routes.foods import router as foods_router


# ==========================================
# 3. CREATE FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="TravelMate API - Recommendation & Safety Pruning Engine",
    description=(
        "Backend API ho tro goi y dia diem, mon an, nha hang, "
        "Random Challenge, Scheduler va Search History."
    ),
    version="1.0.0"
)

_raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:8501,http://127.0.0.1:8501",
)
_allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()] or ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=_allowed_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 4. REGISTER ROUTERS
# ==========================================

# Input
app.include_router(input_router)

# Places recommendation
app.include_router(places_router)

# Food
app.include_router(foods_router)

# Restaurants
app.include_router(restaurants_router)

# TV4: Random Challenge
app.include_router(random_challenge_router)

# TV4: Scheduler
app.include_router(scheduler_router)

# TV4: Search History
app.include_router(search_history_router)


# ==========================================
# 5. HOME API
# ==========================================

@app.get("/")
def home():
    return {
        "message": "TravelMate API is running!",
        "documentation": "/docs",
        "version": "1.0.0",
        "modules": [
            "input",
            "places",
            "foods",
            "restaurants",
            "random-challenge",
            "scheduler",
            "search-history",
        ],
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Kiem tra trang thai tien trinh API va ket noi MongoDB Atlas."""
    try:
        from backend.database import client

        client.admin.command("ping")
        return {
            "status": "ok",
            "database": "connected",
            "version": "1.0.0",
        }
    except Exception as error:
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "database": "disconnected",
                "detail": str(error),
                "version": "1.0.0",
            },
        )
