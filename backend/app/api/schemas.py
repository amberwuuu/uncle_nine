"""
API Request/Response Schemas
"""

from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime


class ArticleSubmitRequest(BaseModel):
    """提交文章的請求"""
    content: Optional[str] = Field(None, description="文章內容（與 source_url 至少提供一個）")
    source_url: Optional[str] = Field(None, description="文章來源 URL（與 content 至少提供一個）")
    author_username: Optional[str] = Field(None, description="作者帳號名稱")

    def model_post_init(self, __context):
        """驗證至少提供 content 或 source_url 之一"""
        if not self.content and not self.source_url:
            raise ValueError("必須提供 content 或 source_url 至少一個")


class SimilarArticle(BaseModel):
    """相似文章"""
    article_id: str
    similarity_score: float
    content: str
    author_username: Optional[str] = None
    posted_at: Optional[datetime] = None


class ArticleSubmitResponse(BaseModel):
    """提交文章的回應"""
    article_id: str
    raw_content: str
    cleaned_content: str
    metadata: dict
    cluster_id: Optional[str] = None
    similar_articles: List[SimilarArticle] = []
    suspicion_score: Optional[float] = None
    message: str


class ErrorResponse(BaseModel):
    """錯誤回應"""
    error: str
    detail: Optional[str] = None
