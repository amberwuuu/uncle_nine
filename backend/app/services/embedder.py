"""
Embedding 服務
使用 OpenAI Embedding API
"""

from typing import List
from openai import AsyncOpenAI
from app.config import settings


class Embedder:
    """文本向量化服務"""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_embedding_model
        self.dimensions = settings.embedding_dimensions

    async def embed(self, text: str) -> List[float]:
        """
        將文本轉換為向量

        Args:
            text: 清洗後的文本

        Returns:
            List[float]: 向量表示 (長度為 embedding_dimensions)
        """
        if not text or text.strip() == "":
            # 空文本返回零向量
            return [0.0] * self.dimensions

        response = await self.client.embeddings.create(
            model=self.model,
            input=text,
            encoding_format="float"
        )

        return response.data[0].embedding

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        批次處理多個文本

        Args:
            texts: 文本列表

        Returns:
            List[List[float]]: 向量列表
        """
        if not texts:
            return []

        # 過濾空文本
        non_empty_texts = [t if t.strip() else " " for t in texts]

        response = await self.client.embeddings.create(
            model=self.model,
            input=non_empty_texts,
            encoding_format="float"
        )

        return [item.embedding for item in response.data]


# 單例
embedder = Embedder()
