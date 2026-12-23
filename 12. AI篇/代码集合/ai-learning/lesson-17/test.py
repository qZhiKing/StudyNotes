import chromadb
from sentence_transformers import SentenceTransformer

# 1. 初始化 Embedding 模型
embedding_model = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


def embed_text(text: str) -> list[float]:
    vector = embedding_model.encode(text, normalize_embeddings=True)

    return vector.tolist()


# 2. 初始化向量数据库
client = chromadb.PersistentClient(path="./chroma_data")

collection = client.get_or_create_collection(
    name="technical_documents", metadata={"hnsw:space": "cosine"}
)


# 3. 准备文档
documents = [
    {
        "id": "doc_001",
        "content": "Vue 项目可以使用路由懒加载减少首屏 JavaScript 加载体积。",
        "category": "frontend",
    },
    {
        "id": "doc_002",
        "content": "Vite 支持通过 Rollup 配置实现代码分割和资源优化。",
        "category": "frontend",
    },
    {
        "id": "doc_003",
        "content": "Webpack 可以通过 Tree Shaking 移除没有使用的代码。",
        "category": "frontend",
    },
    {
        "id": "doc_004",
        "content": "FastAPI 是一个基于 Python 的 Web API 框架。",
        "category": "backend",
    },
    {
        "id": "doc_005",
        "content": "Python 可以使用 Pydantic 对数据进行运行时校验。",
        "category": "backend",
    },
]


# 4. 写入向量数据库
def insert_documents():
    ids = []
    texts = []
    embeddings = []
    metadatas = []

    for item in documents:
        ids.append(item["id"])
        texts.append(item["content"])
        embeddings.append(embed_text(item["content"]))

        metadatas.append({"category": item["category"]})

    collection.upsert(
        ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas
    )


# 5. 执行检索
def search_documents(query: str, top_k: int = 3, category: str | None = None):
    query_vector = embed_text(query)

    query_params = {"query_embeddings": [query_vector], "n_results": top_k}

    if category:
        query_params["where"] = {"category": category}

    return collection.query(**query_params)


# 6. 主程序
if __name__ == "__main__":
    insert_documents()

    results = search_documents(
        query="Vue 项目如何优化首屏加载速度？", top_k=3, category="frontend"
    )
    print(f"检索结果：{results}")
    for index, document_id in enumerate(results["ids"][0]):
        print(f"文档 ID：{document_id}")
        print(f"内容：{results['documents'][0][index]}")
        print(f"距离：{results['distances'][0][index]}")
        print("-" * 50)
