import os

import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL")
MODEL = os.getenv("LLM_MODEL")


def chat():
    if not API_KEY or not BASE_URL or not MODEL:
        raise ValueError("缺少必要的模型 API 配置")

    url = f"{BASE_URL.rstrip('/')}/chat/completions"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": "你是一个专业的 Python 助手",
            },
            {
                "role": "user",
                "content": "请用简单的语言介绍 Python",
            },
        ],
        "temperature": 0.7,
        "stream": False,
    }

    with httpx.Client(timeout=30.0) as client:
        response = client.post(
            url,
            headers=headers,
            json=payload,
        )

        response.raise_for_status()

        result = response.json()

        # print("模型返回结果：")
        # print(result)

        content = result["choices"][0]["message"]["content"]

        print("模型回答：")
        print(content)


if __name__ == "__main__":
    chat()
