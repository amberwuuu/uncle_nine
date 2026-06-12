"""
FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import articles

# 創建 FastAPI 應用
app = FastAPI(
    title="Uncle Nine 九叔 - CIB Detection API",
    description="協同性造假行為（Coordinated Inauthentic Behavior）偵測系統",
    version="0.1.0",
    debug=settings.debug
)

# CORS 設定（開發階段允許所有來源）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: 生產環境改為特定網域
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 註冊路由
app.include_router(
    articles.router,
    prefix=settings.api_prefix,
    tags=["Articles"]
)


@app.get("/")
async def root():
    """健康檢查端點"""
    return {
        "service": "Uncle Nine CIB Detection API",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康檢查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
