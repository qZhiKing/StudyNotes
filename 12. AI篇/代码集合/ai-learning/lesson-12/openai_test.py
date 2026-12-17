import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)


def chat():
    response = client.chat.completions.create(
        model=os.getenv("LLM_MODEL"),
        messages=[
            {
                "role": "system",
                "content": "你是一个专业的 Python 助手",
            },
            {
                "role": "user",
                "content": "什么是 FastAPI？",
            },
        ],
        temperature=0.7,
    )

    print(response.choices[0].message.content)
    print("输入 Token：", response.usage.prompt_tokens)
    print("输出 Token：", response.usage.completion_tokens)
    print("总 Token：", response.usage.total_tokens)


if __name__ == "__main__":
    chat()
