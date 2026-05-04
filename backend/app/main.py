import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import get_settings
from app.database import init_db
from app.api import auth, users, training, plans, analysis, ai_model, ai_recommend

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])
app.include_router(training.router, prefix="/api/training", tags=["训练记录"])
app.include_router(plans.router, prefix="/api/plans", tags=["训练计划"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["体态分析"])
app.include_router(ai_model.router, prefix="/api/ai", tags=["AI模型"])
app.include_router(ai_recommend.router, prefix="/api/ai", tags=["AI智能推荐"])

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": settings.APP_NAME}
