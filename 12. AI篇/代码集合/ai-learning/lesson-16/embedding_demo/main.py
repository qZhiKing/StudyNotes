import os

# NumPy 用于将向量转换为数组，并计算点积和向量长度。
import numpy as np

# 从项目中的 .env 文件加载环境变量。
from dotenv import load_dotenv

# OpenAI 客户端也可以访问兼容 OpenAI Embeddings 接口的第三方服务。
from openai import OpenAI

# 在读取环境变量前，先加载 .env 文件中的配置。
load_dotenv()

# 从环境变量读取 API 密钥、服务地址和 Embedding 模型名称。
api_key = os.getenv("LLM_API_KEY")
base_url = os.getenv("LLM_BASE_URL")
model = os.getenv("EMBEDDING_MODEL")

# 缺少必要配置时尽早报错，避免启动后才调用接口失败。
if not api_key:
    raise ValueError("缺少 LLM_API_KEY")

if not model:
    raise ValueError("缺少 EMBEDDING_MODEL")

# 创建兼容 OpenAI Embeddings 接口的客户端。
client = OpenAI(api_key=api_key, base_url=base_url)

def get_embedding(text: str) -> list[float]:
    # 调用 Embedding 模型，将输入文本转换为语义向量。
    response = client.embeddings.create(model=model, input=text)

    # 返回当前输入对应的第一个向量。
    return response.data[0].embedding

# 待搜索的文档列表；每条文档将与查询文本进行语义相似度比较。
documents = [
    "用户可以在个人中心修改账户密码。",
    "用户可以在订单中心查询订单状态。",
    "用户申请退款需要进入售后服务页面。",
    "用户可以在安全设置中修改登录密码。",
]

# 文档向量与 documents 中的元素保持相同顺序，便于后续配对。
document_vectors = [get_embedding(t) for t in documents]

# 用户的自然语言查询。
query = "忘记密码后在哪里修改？"

# 将查询文本转换为与文档向量维度相同的语义向量。
query_vector = get_embedding(query)

def cosine_similarity(a, b):
    # 将向量转换为浮点数数组，以便使用 NumPy 计算。
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

# 计算两个向量的长度，用于余弦相似度公式的分母。
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    # 零向量没有方向，因此不能作为余弦相似度的输入。
    if norm_a == 0 or norm_b == 0:
        raise ValueError("不能计算零向量相似度")

    # 点积除以向量长度的乘积，得到余弦相似度。
    return float(np.dot(a, b) / (norm_a * norm_b))

# 保存文档及其与查询之间的相似度分数。
results = []

# zip 会同时遍历文档文本和对应的文档向量。
for document, vector in zip(documents, document_vectors):
    # 分数越接近 1，说明查询与该文档在语义上越相近。
    score = cosine_similarity(query_vector, vector)

    results.append({
        "document": document,
        "score": score
    })

# 按相似度分数降序排序，分数最高的文档排在最前面。
results.sort(
    key=lambda item: item["score"],
    reverse=True
)

# 打印排序后的相似度分数和对应文档。
for item in results:
    print(item["score"], item["document"])

# 调试时可以取消注释，用于查看每个向量的维度和前几个数值。
# for i, vector in enumerate(document_vectors):
#     print(f"文本 {i + 1} 的向量维度：{len(vector)}")
#     print(f"文本 {i + 1} 的向量前五个值：{vector[:5]}")
