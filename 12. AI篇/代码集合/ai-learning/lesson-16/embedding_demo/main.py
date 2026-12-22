import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("LLM_API_KEY")
base_url = os.getenv("LLM_BASE_URL")
model = os.getenv("EMBEDDING_MODEL")

if not api_key:
    raise ValueError("缺少 LLM_API_KEY")

if not model:
    raise ValueError("缺少 EMBEDDING_MODEL")


client = OpenAI(api_key=api_key, base_url=base_url)


def get_embedding(text: str) -> list[float]:
    response = client.embeddings.create(model=model, input=text)

    return response.data[0].embedding


text = [
    "用户可以在个人中心修改账户密码。",
    "用户可以在订单中心查询订单状态。",
    "用户申请退款需要进入售后服务页面。",
    "用户可以在安全设置中修改登录密码。",
]

vectors = [get_embedding(t) for t in text]

for i, vector in enumerate(vectors):
    print(f"文本 {i + 1} 的向量维度：{len(vector)}")
    print(f"文本 {i + 1} 的向量前五个值：{vector[:5]}")
