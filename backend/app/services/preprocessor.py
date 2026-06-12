"""
文本前處理 Pipeline
根據設計文件 Step 1 (清洗) 和 Step 2 (正規化)
"""

import re
import emoji
from typing import Dict, List
from opencc import OpenCC


class TextPreprocessor:
    """文本前處理器"""

    def __init__(self):
        # 初始化 OpenCC (簡體轉繁體)
        self.s2t = OpenCC('s2t')  # Simplified to Traditional

        # URL 匹配正則
        self.url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )

        # @mention 匹配正則 (支援中英文用戶名)
        self.mention_pattern = re.compile(r'@([a-zA-Z0-9_一-龥]+)')

        # #hashtag 匹配正則 (支援中英文)
        self.hashtag_pattern = re.compile(r'#([a-zA-Z0-9_一-龥]+)')

        # 全形轉半形對照表
        self.fullwidth_to_halfwidth = str.maketrans(
            'ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ０１２３４５６７８９',
            'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
        )

    def extract_urls(self, text: str) -> List[str]:
        """提取所有 URL"""
        return self.url_pattern.findall(text)

    def extract_mentions(self, text: str) -> List[str]:
        """提取所有 @mention (不含 @ 符號)"""
        return self.mention_pattern.findall(text)

    def extract_hashtags(self, text: str) -> List[str]:
        """提取所有 #hashtag (不含 # 符號)"""
        return self.hashtag_pattern.findall(text)

    def remove_urls(self, text: str) -> str:
        """移除 URL"""
        return self.url_pattern.sub('', text)

    def remove_emoji(self, text: str) -> str:
        """移除 emoji"""
        return emoji.replace_emoji(text, replace='')

    def remove_mentions_and_hashtags(self, text: str) -> str:
        """移除 @mention 和 #hashtag"""
        text = self.mention_pattern.sub('', text)
        text = self.hashtag_pattern.sub('', text)
        return text

    def remove_special_chars(self, text: str) -> str:
        """
        移除特殊符號，保留中英文、數字和基本標點
        基本標點包括：，。！？、；：「」『』（）
        """
        # 保留中文、英文、數字、空格和基本標點
        pattern = r'[^一-龥a-zA-Z0-9\s，。！？、；：「」『』（）,\.!?\-]'
        return re.sub(pattern, '', text)

    def simplified_to_traditional(self, text: str) -> str:
        """簡體轉繁體"""
        return self.s2t.convert(text)

    def fullwidth_to_halfwidth_convert(self, text: str) -> str:
        """全形轉半形"""
        return text.translate(self.fullwidth_to_halfwidth)

    def normalize_whitespace(self, text: str) -> str:
        """正規化空白字符（多個空格/換行合併為單一空格）"""
        # 將所有連續空白字符（空格、Tab、換行）替換為單一空格
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def process(self, raw_text: str) -> Dict[str, any]:
        """
        完整前處理流程

        Args:
            raw_text: 原始文章內容

        Returns:
            {
                "cleaned_content": str,  # 清洗後的文本
                "metadata": {
                    "urls": List[str],
                    "mentions": List[str],
                    "hashtags": List[str],
                }
            }
        """
        # Step 1: 提取元數據（在移除之前）
        urls = self.extract_urls(raw_text)
        mentions = self.extract_mentions(raw_text)
        hashtags = self.extract_hashtags(raw_text)

        # Step 2: 清洗
        text = raw_text
        text = self.remove_urls(text)
        text = self.remove_emoji(text)
        text = self.remove_mentions_and_hashtags(text)
        text = self.remove_special_chars(text)

        # Step 3: 正規化
        text = self.simplified_to_traditional(text)
        text = self.fullwidth_to_halfwidth_convert(text)
        text = self.normalize_whitespace(text)

        return {
            "cleaned_content": text,
            "metadata": {
                "urls": urls,
                "mentions": mentions,
                "hashtags": hashtags,
            }
        }


# 單例
preprocessor = TextPreprocessor()
