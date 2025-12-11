# -*- coding: utf-8 -*-
"""
AI Analysis Module using Gemini API
"""

from google import genai
import json
import os


def load_api_keys():
    """從 api_key.json 載入 API 金鑰"""
    config_path = os.path.join(os.path.dirname(__file__), 'api_key.json')
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"警告: 找不到 {config_path}，使用預設值")
        return {}


class AIAnalyzer:
    """AI 分析器，使用 Gemini API"""

    def __init__(self, api_key=None):
        """
        初始化 AI 分析器

        Args:
            api_key (str): Gemini API 金鑰，如果為 None 則從 api_key.json 讀取
        """
        if api_key is None:
            # 從 api_key.json 讀取
            keys = load_api_keys()
            self.api_key = keys.get('gemini_Key', '')
        else:
            self.api_key = api_key

        self.client = genai.Client(api_key=self.api_key)

    def analyze_meeting(self, transcription_text):
        """
        分析會議記錄

        Args:
            transcription_text (str): 會議轉錄文字

        Returns:
            str: AI 分析結果
        """
        prompt = f"""請分析以下會議記錄，並提供：
1. 會議摘要
2. 主要討論議題
3. 重要決議或結論
4. 待辦事項（如果有）
5. 其他觀察

會議記錄：
{transcription_text}
"""

        response = self.client.models.generate_content(
            model="gemini-2.5-flash",  # 使用正確的模型名稱
            contents=prompt,
        )

        return response.text

    def analyze_with_custom_prompt(self, prompt):
        """
        使用自訂提示詞進行分析

        Args:
            prompt (str): 完整的提示詞（包含規則和內容）

        Returns:
            str: AI 分析結果
        """
        response = self.client.models.generate_content(
            model="gemini-2.5-flash",  # 使用正確的模型名稱
            contents=prompt,
        )

        return response.text

    def custom_query(self, content):
        """
        自訂查詢

        Args:
            content (str): 要查詢的內容

        Returns:
            str: AI 回應
        """
        response = self.client.models.generate_content(
            model="gemini-2.5-flash",  # 使用正確的模型名稱
            contents=content,
        )

        return response.text


# 測試用主程式
if __name__ == "__main__":
    analyzer = AIAnalyzer()
    response_text = analyzer.custom_query("請說一下 為什麼人要睡覺")
    print(response_text)