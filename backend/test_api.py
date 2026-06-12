"""
簡單的 API 測試腳本
用於驗證 /api/articles endpoint 的功能
"""

import asyncio
import httpx
from tests.test_samples import POLITICAL_ATTACK_SAMPLES, FAKE_NEWS_SAMPLES


async def test_submit_articles():
    """測試提交文章 API"""
    base_url = "http://localhost:8000"

    async with httpx.AsyncClient() as client:
        print("🧪 開始測試 Uncle Nine API\n")

        # 測試 1: 提交第一組政治攻擊文案
        print("=" * 60)
        print("測試 1: 提交第一篇政治攻擊文案")
        print("=" * 60)

        for i, sample in enumerate(POLITICAL_ATTACK_SAMPLES[:2], 1):
            print(f"\n📝 提交第 {i} 篇文章:")
            print(f"原文: {sample[:100]}...")

            response = await client.post(
                f"{base_url}/api/articles",
                json={
                    "content": sample,
                    "author_username": f"test_user_{i}"
                }
            )

            if response.status_code == 200:
                result = response.json()
                print(f"✅ 文章 ID: {result['article_id']}")
                print(f"📊 清洗後內容: {result['cleaned_content'][:80]}...")
                print(f"🔍 找到 {len(result['similar_articles'])} 篇相似文章")

                if result['similar_articles']:
                    print(f"⚠️  可疑分數: {result['suspicion_score']}")
                    print(f"💬 {result['message']}")
                    for similar in result['similar_articles']:
                        print(f"   - 相似度 {similar['similarity_score']:.3f}: {similar['content'][:60]}...")
            else:
                print(f"❌ 錯誤: {response.status_code}")
                print(response.text)

            await asyncio.sleep(0.5)

        # 測試 2: 提交假新聞文案
        print("\n" + "=" * 60)
        print("測試 2: 提交假新聞文案")
        print("=" * 60)

        for i, sample in enumerate(FAKE_NEWS_SAMPLES[:2], 1):
            print(f"\n📝 提交第 {i} 篇假新聞:")
            print(f"原文: {sample[:100]}...")

            response = await client.post(
                f"{base_url}/api/articles",
                json={
                    "content": sample,
                    "author_username": f"fake_news_bot_{i}"
                }
            )

            if response.status_code == 200:
                result = response.json()
                print(f"✅ 文章 ID: {result['article_id']}")
                print(f"🔍 找到 {len(result['similar_articles'])} 篇相似文章")

                if result['similar_articles']:
                    print(f"⚠️  可疑分數: {result['suspicion_score']}")
            else:
                print(f"❌ 錯誤: {response.status_code}")

            await asyncio.sleep(0.5)

        print("\n" + "=" * 60)
        print("✨ 測試完成")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_submit_articles())
