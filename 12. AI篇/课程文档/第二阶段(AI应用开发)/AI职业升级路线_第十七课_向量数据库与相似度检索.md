# 第十七课：向量数据库与相似度检索（Vector Database & Similarity Search）

## 一、本课定位与学习目标

上一课学习了 Embedding：将文本转换为向量。本课继续学习如何保存向量、建立索引，并从大量向量中找到与用户问题最相关的内容，为下一课 RAG 做准备。

学习目标：
1. 理解向量数据库的用途，以及它与传统数据库的区别。
2. 理解余弦相似度、欧氏距离和点积。
3. 掌握 Top-K 检索。
4. 理解暴力检索、ANN 和 HNSW 的基本原理。
5. 理解向量记录中的 ID、文本、Embedding 和 Metadata。
6. 使用 Python 与 ChromaDB 完成向量存储、检索、过滤和持久化。

课程路线：第 16 课 Embedding → 第 17 课向量数据库与相似度检索 → 第 18 课 RAG。

## 二、为什么需要向量数据库

传统 SQL 查询擅长精确字段匹配和关键词过滤，例如：

```sql
SELECT * FROM documents
WHERE title LIKE '%Vue%' AND content LIKE '%打包%';
```

但用户可能问“如何让网页加载更快”，文档却写着“通过 JavaScript Code Splitting 降低首屏资源加载量”。两者语义相关，却未必包含相同关键词。

做法是使用同一个兼容的 Embedding 模型，将用户问题和文档转换为向量，再按向量距离或相似度检索。向量相似只表示模型空间中的接近程度，不保证内容正确或一定满足业务需求。

## 三、三种常见相似度/距离计算

### 3.1 余弦相似度

公式：

\[
\operatorname{cosine}(A,B)=\frac{A\cdot B}{\|A\|\|B\|}
\]

它主要衡量两个向量方向的接近程度，通常范围为 -1 到 1。越接近 1，方向越接近；接近 0 表示接近正交；接近 -1 表示方向相反。具体分数分布取决于 Embedding 模型，不能把某个固定分数直接当作质量保证。

### 3.2 欧氏距离

公式：

\[
d(A,B)=\sqrt{\sum_{i=1}^{n}(A_i-B_i)^2}
\]

它衡量向量空间中的直线距离，越小表示越接近，并且会受到向量长度影响。

### 3.3 点积

公式：

\[
A\cdot B=\sum_{i=1}^{n}A_iB_i
\]

点积通常越大表示匹配程度越高，但也受向量长度影响。如果两个向量都经过 L2 归一化，点积等于余弦相似度。

| 方法 | 衡量 | 优劣方向 | 长度影响 |
|---|---|---|---|
| 余弦相似度 | 方向接近程度 | 越大越相似 | 归一化后不受影响 |
| 欧氏距离 | 空间直线距离 | 越小越相似 | 有 |
| 点积 | 对应维度乘积之和 | 通常越大越相似 | 有 |

应优先遵循 Embedding 模型的推荐度量方式，并确保数据库配置一致。

## 四、Top-K 检索

Top-K 表示按相似度或距离排序，返回排名靠前的 K 条结果。例如 `top_k=3` 就返回最相关的三条候选文档。

下面用 NumPy 手动实现余弦相似度和 Top-K，帮助理解原理：

```python
import numpy as np


def cosine_similarity(a, b):
    a = np.array(a)
    b = np.array(b)
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    if denominator == 0:
        raise ValueError("零向量不能计算余弦相似度")
    return float(np.dot(a, b) / denominator)


query_vector = [1.0, 0.8, 0.2]
documents = [
    {"id": "doc_1", "content": "Vue 路由懒加载实践", "vector": [0.9, 0.8, 0.1]},
    {"id": "doc_2", "content": "Vite 代码分割配置", "vector": [0.8, 0.7, 0.2]},
    {"id": "doc_3", "content": "Python 文件读写", "vector": [0.1, 0.2, 0.9]},
]

results = []
for document in documents:
    score = cosine_similarity(query_vector, document["vector"])
    results.append({**document, "score": score})

results.sort(key=lambda item: item["score"], reverse=True)
print(results[:2])
```

暴力计算需要逐条计算查询向量与全部文档向量的相似度。数据量大时成本较高，因此需要索引。

## 五、向量索引与 ANN

### 5.1 暴力检索

Brute Force / Exact Nearest Neighbor 会计算查询向量与所有向量的距离，结果精确，但大规模数据下计算开销较高。

### 5.2 近似最近邻

ANN（Approximate Nearest Neighbor）利用索引结构快速筛选候选向量，再对候选进行比较。通常以少量精确性/召回率损失换取更快的查询速度。

常见索引：

- **Flat**：暴力精确搜索。
- **HNSW**：分层图结构，常用于高性能近似检索。
- **IVF**：将向量聚类分区，优先搜索相关分区。
- **PQ**：向量量化压缩，减少存储和计算成本。

HNSW（Hierarchical Navigable Small World）可以理解为多层图：上层节点较少，用于快速定位区域；下层节点更密集，用于细化搜索。常见参数包括 `M`（图连接度相关参数）和 `ef_search`（查询候选搜索范围相关参数）。具体名称和默认值取决于数据库实现。

## 六、向量数据库保存什么

知识库记录通常包括：

```python
document = {
    "id": "doc_001",
    "content": "Vue 项目可以通过路由懒加载减少首屏资源加载。",
    "embedding": [0.12, 0.23, 0.45, 0.67],
    "metadata": {
        "source": "vue_guide.md",
        "category": "frontend",
        "version": "1.0"
    }
}
```

- `id`：唯一标识。
- `content`：原始文本或文本片段。
- `embedding`：对应向量。
- `metadata`：来源、类别、版本、权限标签等附加信息。

Metadata 可用于过滤，例如只搜索 `category=frontend` 的记录。但 Metadata 过滤不是完整权限系统。权限条件必须由后端根据可信的登录身份生成，不能直接相信模型生成的过滤条件。

## 七、常见向量数据库方案

- **Chroma**：Python 上手方便，适合学习、原型和轻量级项目。本课实战使用它。文档：https://docs.trychroma.com/
- **Milvus**：面向大规模向量检索。文档：https://milvus.io/docs
- **Qdrant**：支持向量检索、Payload 过滤和多种部署方式。文档：https://qdrant.tech/documentation/
- **Weaviate**：提供向量搜索和混合检索能力。文档：https://docs.weaviate.io/
- **pgvector**：PostgreSQL 的向量扩展，适合希望复用现有关系数据库的项目。项目：https://github.com/pgvector/pgvector

本课选择 Chroma，重点学习向量存储、相似度检索和 Metadata 过滤，而不是数据库集群运维。

## 八、Python 实战：ChromaDB

### 8.1 安装依赖

建议使用 Python 3.11 或 3.12：

```bash
pip install chromadb sentence-transformers
```

`sentence-transformers` 首次运行需要下载模型文件，可能需要网络和磁盘空间。

### 8.2 项目结构

```text
vector_search_demo/
├── main.py
└── chroma_data/
```

### 8.3 初始化 Embedding 模型

```python
from sentence_transformers import SentenceTransformer

embedding_model = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


def embed_text(text: str) -> list[float]:
    vector = embedding_model.encode(
        text,
        normalize_embeddings=True
    )
    return vector.tolist()
```

这是一个多语言教学示例模型。生产环境应根据语言、领域数据、效果和维度选择模型。查询和文档向量应使用同一模型及其兼容的编码方式。更换模型通常需要重新生成历史向量。

### 8.4 初始化 Chroma

```python
import chromadb

client = chromadb.PersistentClient(path="./chroma_data")
collection = client.get_or_create_collection(
    name="technical_documents",
    metadata={"hnsw:space": "cosine"}
)
```

`PersistentClient` 将数据持久化到本地目录。Collection 可粗略理解为一个逻辑集合。`hnsw:space` 指定距离度量空间；新建集合时应确认所用 Chroma 版本支持的配置。

### 8.5 准备文档

```python
documents = [
    {
        "id": "doc_001",
        "content": "Vue 项目可以使用路由懒加载减少首屏 JavaScript 加载体积。",
        "category": "frontend"
    },
    {
        "id": "doc_002",
        "content": "Vite 支持通过 Rollup 配置实现代码分割和资源优化。",
        "category": "frontend"
    },
    {
        "id": "doc_003",
        "content": "Webpack 可以通过 Tree Shaking 移除没有使用的代码。",
        "category": "frontend"
    },
    {
        "id": "doc_004",
        "content": "FastAPI 是一个基于 Python 的 Web API 框架。",
        "category": "backend"
    },
    {
        "id": "doc_005",
        "content": "Python 可以使用 Pydantic 对数据进行运行时校验。",
        "category": "backend"
    }
]
```

### 8.6 写入向量数据库

```python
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
    ids=ids,
    documents=texts,
    embeddings=embeddings,
    metadatas=metadatas
)
```

`upsert` 表示存在相同 ID 时更新，不存在时插入，适合重复导入时避免同一 ID 产生重复记录。

### 8.7 执行检索

```python
query = "Vue 项目如何优化首屏加载速度？"
query_vector = embed_text(query)

results = collection.query(
    query_embeddings=[query_vector],
    n_results=3
)
```

结果通常包含 `ids`、`documents`、`metadatas` 和 `distances`。在 cosine 空间下，Chroma 返回的 `distances` 是距离值，不是直接的相似度分数；通常距离越小越接近。

### 8.8 格式化结果

```python
for index, document_id in enumerate(results["ids"][0]):
    print({
        "id": document_id,
        "content": results["documents"][0][index],
        "metadata": results["metadatas"][0][index],
        "distance": results["distances"][0][index]
    })
```

### 8.9 Metadata 过滤

```python
results = collection.query(
    query_embeddings=[query_vector],
    n_results=3,
    where={"category": "frontend"}
)
```

Chroma 的 Metadata 过滤还支持 `$eq`、`$in`、`$and` 等操作符，具体语法以所安装版本的文档为准。

### 8.10 完整示例

```python
import chromadb
from sentence_transformers import SentenceTransformer

embedding_model = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


def embed_text(text: str) -> list[float]:
    vector = embedding_model.encode(text, normalize_embeddings=True)
    return vector.tolist()


client = chromadb.PersistentClient(path="./chroma_data")
collection = client.get_or_create_collection(
    name="technical_documents",
    metadata={"hnsw:space": "cosine"}
)

documents = [
    {"id": "doc_001", "content": "Vue 项目可以使用路由懒加载减少首屏 JavaScript 加载体积。", "category": "frontend"},
    {"id": "doc_002", "content": "Vite 支持通过 Rollup 配置实现代码分割和资源优化。", "category": "frontend"},
    {"id": "doc_003", "content": "Webpack 可以通过 Tree Shaking 移除没有使用的代码。", "category": "frontend"},
    {"id": "doc_004", "content": "FastAPI 是一个基于 Python 的 Web API 框架。", "category": "backend"},
    {"id": "doc_005", "content": "Python 可以使用 Pydantic 对数据进行运行时校验。", "category": "backend"},
]


def insert_documents():
    ids, texts, embeddings, metadatas = [], [], [], []
    for item in documents:
        ids.append(item["id"])
        texts.append(item["content"])
        embeddings.append(embed_text(item["content"]))
        metadatas.append({"category": item["category"]})

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )


def search_documents(
    query: str,
    top_k: int = 3,
    category: str | None = None
):
    query_params = {
        "query_embeddings": [embed_text(query)],
        "n_results": top_k
    }
    if category:
        query_params["where"] = {"category": category}
    return collection.query(**query_params)


if __name__ == "__main__":
    insert_documents()
    results = search_documents(
        query="Vue 项目如何优化首屏加载速度？",
        top_k=3,
        category="frontend"
    )

    for index, document_id in enumerate(results["ids"][0]):
        print(f"文档 ID：{document_id}")
        print(f"内容：{results['documents'][0][index]}")
        print(f"距离：{results['distances'][0][index]}")
        print("-" * 50)
```

## 九、向量数据库与传统数据库如何配合

真实项目中通常不会完全用向量数据库替代 MySQL 或 PostgreSQL：

- 关系型数据库管理用户、订单、权限和业务数据。
- 向量数据库管理 Embedding、向量索引和语义检索。
- 两者可以通过文档 ID 等字段关联。

如果项目已经使用 PostgreSQL，也可以评估 pgvector，把关系数据与向量数据放在同一数据库体系中。

## 十、工程实践注意事项

1. **向量维度一致**：查询向量必须与集合中向量维度一致。
2. **模型空间兼容**：不能因为两个模型输出维度相同，就认为它们的向量可以直接比较。更换 Embedding 模型通常需要重新生成历史向量。
3. **Top-K 不宜盲目增大**：过多候选可能增加耗时、无关内容和后续 Prompt 成本。
4. **相似度不等于正确性**：需要结合阈值、Metadata、关键词检索、重排序和评估集判断检索质量。
5. **权限必须由后端控制**：不能把模型生成的过滤条件当作可信权限依据。
6. **版本与持久化**：锁定依赖版本，备份持久化数据，并在升级前验证集合和索引兼容性。

## 十一、本课总结

| 概念 | 核心理解 |
|---|---|
| 向量数据库 | 保存、管理和检索向量 |
| Embedding | 将文本映射为向量 |
| 余弦相似度 | 衡量向量方向接近程度 |
| 欧氏距离 | 衡量空间直线距离 |
| 点积 | 对应维度乘积之和 |
| Top-K | 返回排名靠前的 K 个结果 |
| ANN | 近似最近邻搜索 |
| HNSW | 分层图索引算法 |
| Metadata | 向量对应的附加信息 |
| 持久化 | 程序重启后仍保留数据 |

核心链路：

```text
用户问题
   ↓
Embedding 模型
   ↓
Query Vector
   ↓
向量数据库
   ↓
相似度检索
   ↓
Top-K 文档
```

## 十二、课后练习

### 练习一：基础向量检索
- [ ] 安装 ChromaDB。
- [ ] 安装 Sentence Transformers。
- [ ] 创建本地向量数据库。
- [ ] 插入至少 10 条技术文档。
- [ ] 根据用户问题检索 Top-3。

### 练习二：Metadata 过滤
- [ ] 给文档增加 `category`。
- [ ] 只检索 `frontend` 类别。
- [ ] 只检索 `backend` 类别。
- [ ] 比较过滤前后的检索结果。

### 练习三：理解相似度
- [ ] 分别计算两个向量的余弦相似度。
- [ ] 计算两个向量的欧氏距离。
- [ ] 计算两个向量的点积。
- [ ] 解释为什么三种方法的结果不同。

### 练习四：工程思考
1. 有 100 万条文档时，为什么不能每次都遍历全部向量？
2. ANN 为什么能够提高检索效率？
3. 更换 Embedding 模型后，为什么通常需要重新生成历史向量？
4. 为什么用户权限不能仅依靠 Metadata 过滤？

## 十三、下一课预告

**第十八课：RAG 基础与完整链路。**

将学习文档加载与解析、文本切分（Chunking）、Embedding 生成、向量数据库存储、用户问题向量化、Top-K 检索、检索内容注入 Prompt，以及大模型基于检索内容生成回答。

第十七课解决“如何找到知识”，第十八课解决“如何利用找到的知识回答问题”。
