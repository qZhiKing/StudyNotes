# 第十六课：Embedding 与向量表示

## 一、本课学习目标

学完本课，你应该能够：

1. 理解 Embedding 的基本概念和工作原理。
2. 区分 Token Embedding 与 Text Embedding。
3. 理解文本如何转换为高维向量。
4. 理解向量维度、向量空间和语义距离。
5. 掌握余弦相似度的计算原理。
6. 使用 Python 调用 Embedding 模型。
7. 使用 NumPy 实现向量相似度计算。
8. 理解 Embedding 模型在 AI 应用中的实际作用。

## 二、为什么需要 Embedding？

### 2.1 计算机如何理解文本？

假设有两句话：

- A：如何重置我的密码？
- B：忘记登录口令后应该怎么办？

两句话用词不同，但表达的需求接近。简单字符串比较只能判断它们不相等，关键词匹配也难以全面处理同义表达、上下文和复杂语义。

### 2.2 Embedding 的解决思路

**Embedding 将文本等数据转换为数值向量，让计算机可以通过数学运算处理它们之间的关系。**

例如，模型可能把不同文本编码为如下向量（仅为教学示意，并非真实模型输出）：

```python
vector_a = [0.12, 0.35, -0.21, 0.48, ...]
vector_b = [0.14, 0.33, -0.19, 0.45, ...]
vector_c = [-0.52, 0.18, 0.61, -0.11, ...]
```

语义接近的文本通常会在向量空间中表现出较高相似度，但这不是绝对保证，效果取决于模型训练目标、领域和文本内容。

## 三、什么是向量？

### 3.1 向量的基本概念

向量可以简单理解为一组有顺序的数值：

```python
vector = [3, 4, 5]
print(vector[0])  # 3
```

一维向量 `[3]` 有 1 个维度，二维向量 `[3, 4]` 有 2 个维度，三维向量 `[3, 4, 5]` 有 3 个维度。

### 3.2 向量维度

向量维度就是向量中数值的数量。Embedding 模型可能输出 384、768、1024、1536 或 3072 维向量，具体取决于模型架构和配置。维度越大不代表效果一定越好。

### 3.3 高维空间

二维向量可以画在平面坐标系中，三维向量可以画在三维空间中。几百或几千维的向量无法直接可视化，但仍然可以进行点积、距离和相似度计算。

### 3.4 Embedding 向量的特殊性

普通向量只是数值集合；Embedding 向量是模型根据训练数据和学习到的表示方式生成的数值表示。它是一种分布式表示，通常不能把某一个维度简单解释为一个明确的人类概念。

## 四、Token Embedding 和 Text Embedding

### 4.1 Token Embedding：模型内部的词元向量

文本先经过 Tokenizer，得到 Token ID，再通过 Embedding Layer 映射为向量。例如：

```text
原始文本 → Tokenizer → Token IDs → Token Embedding
```

如果模型隐藏维度是 768，输入包含 4 个 Token，那么初始向量矩阵形状为 `4 × 768`。带 Batch 维度时，常见形状为：

```text
(batch_size, sequence_length, hidden_size)
```

Token Embedding 是模型输入阶段的初始表示。经过 Transformer 后，每个 Token 还会得到包含上下文信息的隐藏状态。

### 4.2 Text Embedding：整段文本的向量表示

Text Embedding 模型通常将一整段文本编码为固定维度的向量。例如：

```text
输入：如何修改账户密码？
输出：[0.12, 0.35, -0.21, 0.48, ...]
```

输入文本长度可以不同，但在相同模型和相同输出维度配置下，最终向量通常具有固定长度。

### 4.3 两者的区别

| 对比维度 | Token Embedding   | Text Embedding       |
| -------- | ----------------- | -------------------- |
| 主要用途 | 模型内部表示      | 文本语义表示         |
| 输入     | Token ID          | 文本                 |
| 输出     | 每个 Token 的向量 | 整段文本的向量       |
| 典型用途 | Transformer 计算  | 语义检索、聚类、推荐 |

Text Embedding 不能简单理解为把 Token Embedding 数组拼接起来。模型通常会经过上下文编码和池化等处理，形成固定长度表示。

## 五、Text Embedding 如何生成？

### 5.1 文本输入与 Tokenizer

例如文本“如何修改账户登录密码？”先经过 Tokenizer，转换成 Token ID 序列。实际切分方式由具体 Tokenizer 决定。

### 5.2 上下文编码

Token 序列进入模型，经过 Token Embedding 和 Transformer，得到一组包含上下文信息的 Token 表示：

\[
H = [h_1, h_2, \ldots, h_n]
\]

### 5.3 池化（Pooling）

为了得到固定长度的文本向量，模型可能采用不同池化策略：

**Mean Pooling：**

\[
e = \frac{1}{n}\sum_{i=1}^{n}h_i
\]

**CLS Pooling：** 使用指定 CLS Token 的表示。

**Last Token Pooling：** 使用最后一个 Token 的隐藏状态。

具体方式取决于模型架构和训练方式，不能随意替换。模型还可能执行归一化等后处理。

### 5.4 最终输出

最终得到一个固定维度的文本向量，可用于后续相似度计算和检索。

## 六、向量空间中的语义关系

Embedding 模型将文本映射到向量空间。语义相关的文本通常会表现出较高相似度，但 Embedding 并不是保证所有语义相似文本都聚集在一起的完美系统。

例如，“我喜欢吃苹果”和“我喜欢吃香蕉”在主题上可能较接近，而“今天的股票上涨了”可能与它们差异较大。真实结果取决于所用模型。

## 七、余弦相似度（Cosine Similarity）

### 7.1 数学公式

两个向量 A 和 B 的余弦相似度为：

\[
\operatorname{cosine}(A,B)=\frac{A\cdot B}{\|A\|\|B\|}
\]

其中，`A · B` 是点积，`||A||` 和 `||B||` 是向量模长。理论取值范围为 -1 到 1：接近 1 表示方向接近，接近 0 表示接近正交，接近 -1 表示方向相反。

对于特定训练的文本 Embedding 模型，实际分数分布可能集中在较窄区间，不能把某个阈值当成所有模型通用标准。

### 7.2 手动计算

设：

\[
A=[1,2],\quad B=[2,3]
\]

点积：

\[
A\cdot B=1\times2+2\times3=8
\]

模长：

\[
\|A\|=\sqrt{5},\quad \|B\|=\sqrt{13}
\]

因此：

\[
\operatorname{cosine}(A,B)=\frac{8}{\sqrt{5}\sqrt{13}}\approx0.9923
\]

### 7.3 使用 NumPy 实现

安装：

```bash
pip install numpy
```

代码：

```python
import numpy as np


def cosine_similarity(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    if a.shape != b.shape:
        raise ValueError("向量维度不一致")

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:
        raise ValueError("零向量无法计算余弦相似度")

    return float(np.dot(a, b) / (norm_a * norm_b))


print(cosine_similarity([1, 2], [2, 3]))
```

### 7.4 向量归一化

向量 `[3, 4]` 的模长是 5，归一化后为 `[0.6, 0.8]`，模长为 1。

```python
import numpy as np


def normalize(vector):
    vector = np.asarray(vector, dtype=float)
    norm = np.linalg.norm(vector)

    if norm == 0:
        raise ValueError("零向量不能归一化")

    return vector / norm


print(normalize([3, 4]))  # [0.6 0.8]
```

当两个向量都已归一化时，它们的点积等于余弦相似度。归一化不会改变非零向量的方向，也不会改变余弦相似度。

## 八、使用 Python 调用 Embedding API

### 8.1 Embedding API

典型 OpenAI-compatible API 调用形式：

```python
response = client.embeddings.create(
    model="your-embedding-model",
    input="如何修改账户密码？"
)
```

`model` 指定 Embedding 模型，`input` 是待向量化文本，向量通常从 `response.data[0].embedding` 获取。具体参数和兼容性以服务商文档为准。

### 8.2 安装依赖

```bash
pip install openai python-dotenv numpy
```

项目结构：

```text
embedding_demo/
├── .env
├── main.py
└── requirements.txt
```

`.env`：

```env
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://your-provider.example/v1
EMBEDDING_MODEL=your-embedding-model
```

以上 Base URL 和模型名仅为占位内容，应替换为实际服务商配置。API Key 必须保存在后端环境中，不要放进 Vue 浏览器代码或提交到 Git。

`main.py`：

```python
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
    response = client.embeddings.create(
        model=model,
        input=text
    )
    return response.data[0].embedding


vector = get_embedding("如何修改账户密码？")
print("向量维度：", len(vector))
print("向量前五个值：", vector[:5])
```

### 8.3 批量生成 Embedding

```python
texts = [
    "如何修改账户密码？",
    "忘记密码应该怎么办？",
    "如何申请退款？",
    "如何查询订单状态？"
]

response = client.embeddings.create(
    model=model,
    input=texts
)

vectors = [item.embedding for item in response.data]
```

不同服务商对单次输入数量、总 Token 数和请求大小可能有限制。应按服务商要求控制批次，并根据响应中的 `index` 或接口规定保持文本与向量的正确对应关系。

## 九、实战：实现简单语义搜索

假设知识库中有以下文档：

```python
documents = [
    "用户可以在个人中心修改账户密码。",
    "用户可以在订单中心查询订单状态。",
    "用户申请退款需要进入售后服务页面。",
    "用户可以在安全设置中修改登录密码。"
]
```

### 9.1 生成文档向量

```python
document_vectors = [get_embedding(document) for document in documents]
```

### 9.2 生成查询向量

```python
query = "忘记密码后在哪里修改？"
query_vector = get_embedding(query)
```

查询和文档应使用兼容的 Embedding 模型及相同向量空间。如果模型区分 Query / Document 编码方式，应遵循其推荐用法。

### 9.3 计算相似度并排序

```python
results = []

for document, vector in zip(documents, document_vectors):
    score = cosine_similarity(query_vector, vector)
    results.append({
        "document": document,
        "score": score
    })

results.sort(key=lambda item: item["score"], reverse=True)

for item in results:
    print(item["score"], item["document"])
```

这个流程已经构成最基础的语义检索：文档向量化、查询向量化、相似度计算、排序并返回 Top-K。当前示例把向量放在 Python 内存中，适合学习和小规模验证；数据规模增大后，需要考虑向量索引和向量数据库。

## 十、Embedding 工程实践中的重要问题

### 10.1 向量维度必须一致

不同维度的向量不能直接进行点积或余弦相似度计算。查询向量和文档向量必须来自兼容的向量空间，维度一致。

### 10.2 不要随意更换 Embedding 模型

模型 A 和模型 B 即使输出维度相同，也不代表向量空间兼容。更换模型通常需要重新生成已有文档的向量，避免将不同空间的向量直接比较。

### 10.3 文本长度限制

Embedding 模型通常有最大输入 Token 数限制。长文档可能需要切分成较小文本块（Chunking）。具体切分策略将在后续 RAG 课程中学习。

### 10.4 Embedding 不等于关键词搜索

Embedding 更关注语义相似度，但对订单编号、手机号、产品型号等精确标识符，纯向量检索未必可靠。实际系统可能结合关键词检索、语义向量检索、元数据过滤和混合检索。

### 10.5 Embedding 的成本与缓存

云端 Embedding API 需要考虑输入 Token 数、调用次数、批处理效率、文档更新频率和向量存储空间。文档没有变化时，不必每次用户提问都重新生成文档向量。更合理的流程是：

```text
文档新增或更新
    ↓
生成 Embedding
    ↓
保存向量
    ↓
用户查询时只生成查询向量
    ↓
执行相似度检索
```

## 十一、本课知识总结

| 核心概念          | 需要理解的内容                |
| ----------------- | ----------------------------- |
| Embedding         | 将数据映射为数值向量          |
| Vector            | 有序数值组成的向量            |
| Dimension         | 向量的维度                    |
| Token Embedding   | 模型内部的 Token 初始向量表示 |
| Text Embedding    | 整段文本的向量表示            |
| Transformer       | 对 Token 表示进行上下文编码   |
| Pooling           | 将 Token 级表示汇总为文本表示 |
| Cosine Similarity | 衡量两个向量方向的相似程度    |
| Normalization     | 将向量缩放到单位长度          |
| Semantic Search   | 根据文本语义相似度检索内容    |

核心知识链路：

```text
自然语言文本
    ↓
Embedding 模型
    ↓
高维向量
    ↓
向量相似度计算
    ↓
语义检索
```

## 十二、课后练习

### 练习一：理解向量

- [ ] 使用 Python 定义一个二维向量。
- [ ] 计算向量的模长。
- [ ] 实现向量归一化。
- [ ] 理解向量维度和向量空间的概念。

### 练习二：实现余弦相似度

- [ ] 使用 NumPy 实现余弦相似度。
- [ ] 测试两个方向相同的向量。
- [ ] 测试两个方向相反的向量。
- [ ] 处理零向量和维度不一致的情况。

### 练习三：调用 Embedding API

- [ ] 配置 `.env`。
- [ ] 调用 Embedding API。
- [ ] 获取文本向量。
- [ ] 打印向量维度。
- [ ] 批量生成多条文本的向量。

### 练习四：实现简单语义搜索

- [ ] 准备至少 5 条业务文档。
- [ ] 为文档生成 Embedding。
- [ ] 为用户问题生成 Embedding。
- [ ] 计算余弦相似度。
- [ ] 按相似度排序，输出 Top-3。

**思考题：** 如果文档向量使用模型 A 生成，而用户查询向量使用模型 B 生成，即使两个模型的向量维度完全相同，为什么也不建议直接比较？

## 十三、下一课预告

**第十七课：向量数据库与相似度检索。**

下一课将继续学习：

1. 为什么不能一直把向量保存在 Python 列表中？
2. 向量数据库与普通关系型数据库有什么区别？
3. 什么是向量索引？
4. 什么是 ANN（Approximate Nearest Neighbor）？
5. 余弦相似度、欧氏距离和内积有什么区别？
6. 如何使用 Python 接入向量数据库？
7. 如何实现 Top-K 向量检索？

学完第十七课后，就具备构建基础 RAG 检索层所需的核心知识。
