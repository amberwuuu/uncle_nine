"""
POST /api/articles endpoint
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional
import uuid
from datetime import datetime

from app.api.schemas import (
    ArticleSubmitRequest,
    ArticleSubmitResponse,
    SimilarArticle,
    ErrorResponse
)
from app.services.preprocessor import preprocessor
from app.services.embedder import embedder

router = APIRouter()


# 臨時存儲（POC 階段，之後會換成資料庫）
# 格式: {article_id: {raw_content, cleaned_content, embedding, metadata, submitted_at}}
TEMP_STORAGE = {}


@router.post(
    "/articles",
    response_model=ArticleSubmitResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    },
    summary="提交文章進行 CIB 檢測",
    description="提交文章內容或 URL，系統會進行前處理、embedding 和相似度比對"
)
async def submit_article(
    request: ArticleSubmitRequest,
    background_tasks: BackgroundTasks
) -> ArticleSubmitResponse:
    """
    提交文章進行協同性造假行為（CIB）檢測

    處理流程：
    1. 取得文章內容（直接提供或從 URL 抓取）
    2. 文本前處理（清洗、正規化）
    3. 生成 embedding 向量
    4. 與現有文章進行相似度比對
    5. 叢集歸類（如果相似度 > threshold）
    6. 回傳分析結果
    """

    try:
        # Step 1: 取得文章內容
        if request.content:
            raw_content = request.content
        elif request.source_url:
            # TODO: Phase 2 實作從 URL 抓取內容
            raise HTTPException(
                status_code=400,
                detail="目前僅支援直接提交 content，source_url 功能將在後續版本實作"
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="必須提供 content 或 source_url"
            )

        # Step 2: 文本前處理
        processed = preprocessor.process(raw_content)
        cleaned_content = processed["cleaned_content"]
        metadata = processed["metadata"]

        # 檢查清洗後的內容是否為空
        if not cleaned_content or cleaned_content.strip() == "":
            raise HTTPException(
                status_code=400,
                detail="文章清洗後內容為空，請提供有效的文字內容"
            )

        # Step 3: 生成 embedding
        embedding = await embedder.embed(cleaned_content)

        # Step 4: 儲存到臨時存儲
        article_id = str(uuid.uuid4())
        TEMP_STORAGE[article_id] = {
            "raw_content": raw_content,
            "cleaned_content": cleaned_content,
            "embedding": embedding,
            "metadata": metadata,
            "author_username": request.author_username,
            "submitted_at": datetime.utcnow()
        }

        # Step 5: 相似度比對（與所有現有文章比對）
        similar_articles = await find_similar_articles(
            article_id=article_id,
            embedding=embedding,
            threshold=0.85
        )

        # Step 6: 決定回應訊息
        if similar_articles:
            message = f"找到 {len(similar_articles)} 篇相似文章，可能為 CIB 行為"
            cluster_id = "temp_cluster_1"  # TODO: 實作叢集邏輯
            suspicion_score = calculate_suspicion_score(len(similar_articles))
        else:
            message = "未找到相似文章，目前無法判定為 CIB 行為"
            cluster_id = None
            suspicion_score = None

        return ArticleSubmitResponse(
            article_id=article_id,
            raw_content=raw_content,
            cleaned_content=cleaned_content,
            metadata=metadata,
            cluster_id=cluster_id,
            similar_articles=similar_articles,
            suspicion_score=suspicion_score,
            message=message
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"處理文章時發生錯誤: {str(e)}"
        )


async def find_similar_articles(
    article_id: str,
    embedding: list[float],
    threshold: float = 0.85
) -> list[SimilarArticle]:
    """
    找出相似文章

    Args:
        article_id: 當前文章 ID（排除自己）
        embedding: 當前文章的向量
        threshold: 相似度閾值

    Returns:
        相似文章列表（按相似度排序）
    """
    similar = []

    for stored_id, stored_data in TEMP_STORAGE.items():
        # 跳過自己
        if stored_id == article_id:
            continue

        # 計算 cosine similarity
        similarity = cosine_similarity(embedding, stored_data["embedding"])

        if similarity >= threshold:
            similar.append(
                SimilarArticle(
                    article_id=stored_id,
                    similarity_score=round(similarity, 4),
                    content=stored_data["cleaned_content"][:200] + "...",  # 截斷顯示
                    author_username=stored_data.get("author_username"),
                    posted_at=stored_data.get("submitted_at")
                )
            )

    # 按相似度排序（高到低）
    similar.sort(key=lambda x: x.similarity_score, reverse=True)

    return similar


def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    """
    計算 cosine similarity

    Args:
        vec1, vec2: 兩個向量

    Returns:
        相似度分數 (0-1)
    """
    import math

    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    magnitude1 = math.sqrt(sum(a * a for a in vec1))
    magnitude2 = math.sqrt(sum(b * b for b in vec2))

    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0

    return dot_product / (magnitude1 * magnitude2)


def calculate_suspicion_score(similar_count: int) -> float:
    """
    簡單的可疑分數計算（POC 版本）

    Args:
        similar_count: 相似文章數量

    Returns:
        可疑分數 (0-1)
    """
    # 簡單線性映射: 1篇 -> 0.3, 5篇以上 -> 1.0
    if similar_count == 0:
        return 0.0
    elif similar_count == 1:
        return 0.3
    elif similar_count >= 5:
        return 1.0
    else:
        # 線性插值
        return 0.3 + (similar_count - 1) * (0.7 / 4)
