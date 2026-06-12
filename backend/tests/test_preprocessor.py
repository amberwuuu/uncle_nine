"""
測試文本前處理器
"""

import pytest
from app.services.preprocessor import TextPreprocessor


@pytest.fixture
def preprocessor():
    return TextPreprocessor()


def test_extract_urls(preprocessor):
    """測試 URL 提取"""
    text = "看這篇新聞 https://example.com/article 和 http://test.com"
    urls = preprocessor.extract_urls(text)
    assert len(urls) == 2
    assert "https://example.com/article" in urls
    assert "http://test.com" in urls


def test_extract_mentions(preprocessor):
    """測試 @mention 提取"""
    text = "@柯文哲 和 @user123 都被提到了"
    mentions = preprocessor.extract_mentions(text)
    assert len(mentions) == 2
    assert "柯文哲" in mentions
    assert "user123" in mentions


def test_extract_hashtags(preprocessor):
    """測試 #hashtag 提取"""
    text = "#台北市 #下架民進黨 #2024"
    hashtags = preprocessor.extract_hashtags(text)
    assert len(hashtags) == 3
    assert "台北市" in hashtags
    assert "下架民進黨" in hashtags
    assert "2024" in hashtags


def test_remove_emoji(preprocessor):
    """測試 emoji 移除"""
    text = "今天天氣很好😊☀️🌈"
    result = preprocessor.remove_emoji(text)
    assert "😊" not in result
    assert "☀️" not in result
    assert "🌈" not in result
    assert "今天天氣很好" in result


def test_simplified_to_traditional(preprocessor):
    """測試簡轉繁"""
    text = "这个视频太好了，点赞支持"
    result = preprocessor.simplified_to_traditional(text)
    assert "這個" in result
    assert "視頻" in result or "影片" in result or "視訊" in result  # OpenCC 可能有不同轉換結果
    assert "點贊" in result or "點讚" in result


def test_fullwidth_to_halfwidth(preprocessor):
    """測試全形轉半形"""
    text = "ＡＢＣ１２３"
    result = preprocessor.fullwidth_to_halfwidth_convert(text)
    assert result == "ABC123"


def test_full_process_sample1(preprocessor):
    """測試完整流程 - 政治攻擊文案"""
    raw_text = "民进党執政8年💩台湾经济倒退噜！看看物价飙涨📈年轻人买不起房🏠賴清德還有脸说经济成长？笑死人了😂#下架民進黨"

    result = preprocessor.process(raw_text)

    # 檢查清洗後的文本
    cleaned = result["cleaned_content"]
    assert "💩" not in cleaned  # emoji 應被移除
    assert "📈" not in cleaned
    assert "🏠" not in cleaned
    assert "😂" not in cleaned
    assert "#下架民進黨" not in cleaned  # hashtag 應被移除

    # 檢查繁簡轉換
    assert "民進黨" in cleaned or "民进党" not in cleaned  # 簡體應轉繁體
    assert "台灣" in cleaned or "台湾" not in cleaned

    # 檢查 metadata
    assert "hashtags" in result["metadata"]
    assert "下架民進黨" in result["metadata"]["hashtags"]


def test_full_process_sample2(preprocessor):
    """測試完整流程 - 假新聞散播"""
    raw_text = "震驚！🚨台北市政府被爆料图利财团!! @柯文哲 涉嫌收贿5000万,证据确凿📸 https://fake-news-site.com/article1"

    result = preprocessor.process(raw_text)

    cleaned = result["cleaned_content"]

    # 檢查 URL 被移除
    assert "https://fake-news-site.com" not in cleaned

    # 檢查 mention 被移除
    assert "@柯文哲" not in cleaned

    # 檢查 emoji 被移除
    assert "🚨" not in cleaned
    assert "📸" not in cleaned

    # 檢查 metadata 正確提取
    assert len(result["metadata"]["urls"]) == 1
    assert "https://fake-news-site.com/article1" in result["metadata"]["urls"]
    assert "柯文哲" in result["metadata"]["mentions"]

    # 檢查簡轉繁
    assert "圖利" in cleaned or "图利" not in cleaned
    assert "財團" in cleaned or "财团" not in cleaned


def test_normalize_whitespace(preprocessor):
    """測試空白字符正規化"""
    text = "這是   多個\n\n空格   和\t換行"
    result = preprocessor.normalize_whitespace(text)
    assert result == "這是 多個 空格 和 換行"


def test_empty_text(preprocessor):
    """測試空文本"""
    result = preprocessor.process("")
    assert result["cleaned_content"] == ""
    assert result["metadata"]["urls"] == []
    assert result["metadata"]["mentions"] == []
    assert result["metadata"]["hashtags"] == []


def test_special_chars_removal(preprocessor):
    """測試特殊符號移除"""
    text = "注意⚠️⚠️⚠️ 台中火力發電廠💥💥"
    cleaned = preprocessor.remove_special_chars(preprocessor.remove_emoji(text))
    assert "⚠️" not in cleaned
    assert "💥" not in cleaned
    assert "台中火力發電廠" in cleaned
