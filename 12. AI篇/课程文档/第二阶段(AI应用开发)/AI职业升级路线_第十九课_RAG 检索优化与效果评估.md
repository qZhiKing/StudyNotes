# 第十九课：RAG 检索优化与效果评估

## 一、本课学习目标

完成本课后，你应该能够：

1. 分析影响 RAG 检索效果的主要因素。
2. 理解 Chunk Size、Overlap、Top-K 和相似度阈值的作用。
3. 理解向量检索与关键词检索的差异。
4. 使用 BM25 实现关键词检索。
5. 理解并实现 Hybrid Search（混合检索）。
6. 理解 Rerank（重排序）以及 Cross-Encoder 的作用。
7. 使用 Recall@K、Precision@K、MRR 等指标评估检索效果。
8. 建立基础 RAG 检索评估流程。

本课沿用 Python + ChromaDB，重点放在检索质量与评估，而不是重新讲解整条 RAG 链路。

---

## 二、RAG 的质量问题出在哪里？

完整 RAG 至少包含两个阶段：

- Retrieval：找到与问题相关的资料。
- Generation：根据问题和检索资料生成答案。

检索阶段可能出现：文档解析丢失、Chunk 切分不合理、语义匹配不准确、关键词遗漏、Top-K 不合理、排序不理想。生成阶段则可能出现模型忽略证据、上下文过长或自行补充信息。

本课主要优化检索阶段，并建立客观评估方法。检索阶段没有提供正确证据时，单纯更换更强的 LLM 往往无法根本解决问题。

## 三、Chunking 优化

### 3.1 为什么 Chunk 策略会影响检索

Embedding 模型把输入文本映射为向量。如果一个 Chunk 同时包含多个主题，向量可能无法充分表达其中某个具体主题；如果 Chunk 太短，又可能丢失定义、条件和上下文。

常见问题：

- Chunk 太大：主题混杂、检索粒度粗、上下文噪声增加。
- Chunk 太小：语义不完整、条件与结论被拆开、需要更多结果才能还原上下文。
- Overlap 太小：跨边界信息可能丢失。
- Overlap 太大：重复内容增多，增加存储和检索噪声。

### 3.2 不要把字符数等同于 Token 数

第十八课的基础切分示例按 Python 字符数量切分。字符数不等于模型 Token 数，中文、英文、代码和数字的 Token 化方式也不同。生产系统应了解 Embedding 模型的最大输入长度，必要时使用对应 tokenizer 或按结构切分。

### 3.3 优先尊重文档结构

推荐的基础优先级：

1. 尽量按章节标题切分。
2. 再按段落切分。
3. 对仍然过长的段落继续切分。
4. 只有在缺少结构信息时，才主要依赖固定长度切分。

对于表格、代码、FAQ 和规章制度，应使用适合其结构的解析和切分策略。不要把表格每一行随意切开，否则条件、列名和数值可能失去关联。

### 3.4 用实验选择 Chunk 参数

不要认为某个 Chunk Size 是所有场景的最佳值。可以建立实验组，例如：

| 实验 | Chunk Size（字符示例） | Overlap |
|---|---:|---:|
| A | 300 | 40 |
| B | 500 | 80 |
| C | 800 | 100 |

在同一批测试问题上比较 Recall@K、Precision@K、上下文长度和响应耗时。注意这些数字只是实验起点，不是通用最佳参数。

## 四、Top-K 与相似度阈值

### 4.1 Top-K

Top-K 表示每个问题返回排名靠前的 K 个候选 Chunk。

- K 太小：相关证据可能被漏掉，召回率下降。
- K 太大：无关内容增多，噪声、Token 消耗和延迟上升。

应根据测试集比较不同 K，而不是凭直觉固定一个值。

### 4.2 相似度阈值

阈值用于过滤相关性不足的候选结果。但必须先确认向量库返回的是 similarity 还是 distance：

- 相似度通常越大越接近。
- 距离通常越小越接近。

第十七、十八课使用 Chroma 的 cosine 空间时，查询结果中的 `distances` 是距离，不应把它误当成相似度。不同距离度量、归一化方式和数据库实现下，分数范围及含义可能不同，不要跨模型或跨配置直接复用阈值。

### 4.3 示例：过滤 Chroma 检索结果

```python
result = collection.query(
    query_embeddings=[query_vector.tolist()],
    n_results=8,
    include=["documents", "metadatas", "distances"]
)

items = []
for document, metadata, distance in zip(
    result["documents"][0],
    result["metadatas"][0],
    result["distances"][0]
):
    # 示例阈值仅用于说明逻辑，必须通过评估集校准
    if distance <= 0.45:
        items.append({
            "content": document,
            "metadata": metadata,
            "distance": distance
        })
```

这里先取较多候选，再按距离过滤。`0.45` 不是通用推荐值，必须基于当前 Embedding 模型、距离定义和业务测试集确定。还要处理过滤后没有结果的情况。

## 五、向量检索与关键词检索

### 5.1 向量检索（Dense Retrieval）

将 Query 和文档转换为稠密向量，再根据向量距离或相似度寻找候选内容。

优点：
- 能处理一定程度的同义表达和语义改写。
- 用户不必与文档使用完全相同的词语。

局限：
- 对精确编号、产品型号、错误码、专有名词和罕见缩写未必可靠。
- 语义相近不一定代表事实相关。

### 5.2 关键词检索（Sparse Retrieval）

关键词检索关注 Query 与文档中的词项匹配。经典方法包括 TF-IDF 和 BM25。

BM25 会考虑词项在文档中的出现情况、词项在整个语料中的稀有程度，以及文档长度等因素。它不需要把文本转换为稠密 Embedding。

优点：精确关键词、编号、型号和专有名词检索通常很有价值。

局限：同义词、改写和语义表达差异可能导致漏检；中文还需要合适的分词或 tokenization。

### 5.3 BM25 Python 示例

安装：

```bash
pip install rank-bm25 jieba
```

示例：

```python
import jieba
from rank_bm25 import BM25Okapi

chunks = [
    "员工申请年假需要提前三个工作日提交审批。",
    "工作满一年不满十年的员工，每年享有五天年假。",
    "研发项目上线前需要完成代码评审和测试。",
    "病假申请需要提供符合规定的证明材料。",
]

# 中文示例使用 jieba 分词；实际项目需要验证分词效果
tokenized_corpus = [list(jieba.cut(text)) for text in chunks]
bm25 = BM25Okapi(tokenized_corpus)

query = "请年假要提前几天申请"
tokenized_query = list(jieba.cut(query))
scores = bm25.get_scores(tokenized_query)

ranked = sorted(
    zip(chunks, scores),
    key=lambda item: item[1],
    reverse=True
)

for text, score in ranked[:3]:
    print(score, text)
```


BM25 分数不是概率，不应解释为“答案正确的概率”。中文分词质量会显著影响结果。对代码、编号和英文缩写，可以考虑保留原始 token 或定制分词规则。

## 六、Hybrid Search：混合检索

### 6.1 为什么需要混合检索

向量检索擅长语义相关性，BM25 擅长词项精确匹配。实际业务问题往往同时包含两类需求，例如：

- “年假怎么申请？”——偏语义表达。
- “制度 HR-2026-017 的第 4.2 条是什么？”——偏精确编号。

混合检索将两种检索方式的候选结果结合，减少单一检索方式的盲区。

### 6.2 不要直接相加原始分数

向量距离、向量相似度和 BM25 分数的尺度通常不同，直接相加没有可靠意义。常见融合方式之一是 Reciprocal Rank Fusion（RRF），它根据各检索列表中的排名进行融合。

### 6.3 RRF 原理

对某个文档在每个检索列表中的排名计算贡献：

\[
RRF(d)=\sum_{r\in R}\frac{1}{k+rank_r(d)}
\]

其中：
- `d` 是候选文档或 Chunk。
- `R` 是不同检索器产生的排名列表。
- `rank_r(d)` 是 d 在检索器 r 中的名次，通常从 1 开始。
- `k` 是平滑常数，常见示例值为 60，但应按系统实践选择。

### 6.4 Python RRF 实现

```python
from collections import defaultdict


def reciprocal_rank_fusion(rankings, k: int = 60):
    scores = defaultdict(float)

    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] += 1 / (k + rank)

    return sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )


vector_ranking = ["chunk-2", "chunk-1", "chunk-3"]
bm25_ranking = ["chunk-1", "chunk-4", "chunk-2"]

fused = reciprocal_rank_fusion(
    [vector_ranking, bm25_ranking]
)

print(fused)
```

实际实现时，两个检索器必须使用稳定且可对应的 Chunk ID。融合后可以取前 N 个候选，再交给 Reranker 排序。

## 七、Rerank：重排序

### 7.1 为什么需要 Rerank

初次检索的目标通常是快速召回候选资料。候选集合中可能同时存在真正相关和表面相似的文本。

Rerank 会对 Query 与每个候选 Chunk 做更精细的相关性判断，然后重新排序。

典型流程：

```text
用户 Query
   |
   +---- 向量检索 ----+
   |                 |
   +---- BM25 检索 ---+  -> 候选合并 / RRF
                              |
                              v
                         Top-N 候选
                              |
                              v
                           Rerank
                              |
                              v
                         Top-K 结果
                              |
                              v
                         Prompt + LLM
```

### 7.2 Bi-Encoder 与 Cross-Encoder

Bi-Encoder（双编码器）：
- 分别编码 Query 和文档。
- 文档向量可以提前计算并存储。
- 适合大规模候选召回，检索速度快。

Cross-Encoder（交叉编码器）：
- 将 Query 和候选文本成对输入模型。
- 模型直接评估这对文本的相关性。
- 通常排序质量更好，但每个 Query-Chunk 对都需要计算，成本更高。

因此常见架构是：先用向量检索或 BM25 快速召回几十条候选，再用 Cross-Encoder 对候选重排序，最后选少量结果交给 LLM。

### 7.3 Cross-Encoder Python 示例

安装：

```bash
pip install sentence-transformers
```

代码：

```python
from sentence_transformers import CrossEncoder

reranker = CrossEncoder(
    "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
)

query = "请年假需要提前几天申请？"
candidates = [
    "员工申请年假需要提前三个工作日提交审批。",
    "工作满一年不满十年的员工，每年享有五天年假。",
    "员工福利包括节日礼品和年度体检。",
]

pairs = [(query, text) for text in candidates]
scores = reranker.predict(pairs)

reranked = sorted(
    zip(candidates, scores),
    key=lambda item: item[1],
    reverse=True
)

for text, score in reranked:
    print(round(float(score), 4), text)
```

模型名称仅为示例，实际使用前需要确认模型适合目标语言、许可协议、部署资源和输入长度。Reranker 分数通常是模型相关的相关性分数，不应直接当作概率。

## 八、检索效果评估

优化不能只看几个案例，也不能只凭“感觉答案更好了”。需要构建固定测试集并使用指标比较。

### 8.1 建立评估数据集

每条测试样本至少包含：

- `query`：用户问题。
- `relevant_chunk_ids`：人工标注的相关 Chunk ID。
- 可选的标准答案、来源文档和问题类别。

示例：

```python
evaluation_set = [
    {
        "query": "请年假需要提前几天申请？",
        "relevant_chunk_ids": ["leave-001-chunk-0"]
    },
    {
        "query": "工作满五年有几天年假？",
        "relevant_chunk_ids": ["leave-001-chunk-1"]
    },
]
```

相关性标注应由熟悉业务资料的人审核。一个问题可能有多个相关 Chunk，不能只标注唯一答案片段。

### 8.2 Precision@K

Precision@K 表示检索返回的前 K 条结果中，有多少比例是相关结果：

\[
Precision@K=\frac{前K条中相关结果数量}{K}
\]

如果前 5 条里有 3 条相关，则 Precision@5 = 3/5 = 0.6。

### 8.3 Recall@K

Recall@K 表示所有已标注相关结果中，有多少被前 K 条检索结果找到了：

\[
Recall@K=\frac{前K条中相关结果数量}{全部相关结果数量}
\]

如果一共有 4 个相关 Chunk，前 5 条找到了 3 个，则 Recall@5 = 3/4 = 0.75。

Precision 更关注结果是否干净；Recall 更关注相关证据有没有被找全。知识问答通常需要重视 Recall，但过高的 Recall 可能伴随更多噪声，需要结合上下文长度和生成效果判断。

### 8.4 MRR（Mean Reciprocal Rank）

MRR 关注第一个相关结果出现得有多靠前：

\[
RR(q)=\frac{1}{第一个相关结果的排名}
\]

\[
MRR=\frac{1}{|Q|}\sum_{q\in Q}RR(q)
\]

如果第一个相关结果排在第 1 位，RR=1；排在第 2 位，RR=0.5；排在第 4 位，RR=0.25。MRR 是所有问题 RR 的平均值。

### 8.5 nDCG（了解）

当相关性不只是“相关/不相关”，而是有多个等级（例如 0=不相关、1=部分相关、2=高度相关）时，可以使用 nDCG 衡量排序质量。它会考虑相关结果的位置，并对靠前的结果给予更高权重。本课先理解用途，后续需要时再实现完整计算。

### 8.6 Python 计算 Precision@K、Recall@K 和 MRR

```python
def precision_at_k(retrieved_ids, relevant_ids, k: int):
    if k <= 0:
        raise ValueError("k 必须大于 0")

    top_k = retrieved_ids[:k]
    hits = sum(1 for item in top_k if item in relevant_ids)
    return hits / k


def recall_at_k(retrieved_ids, relevant_ids, k: int):
    if not relevant_ids:
        return 0.0

    top_k = retrieved_ids[:k]
    hits = sum(1 for item in top_k if item in relevant_ids)
    return hits / len(relevant_ids)


def reciprocal_rank(retrieved_ids, relevant_ids):
    for rank, item in enumerate(retrieved_ids, start=1):
        if item in relevant_ids:
            return 1 / rank
    return 0.0


retrieved = ["chunk-a", "chunk-b", "chunk-c", "chunk-d"]
relevant = {"chunk-b", "chunk-d"}

print("Precision@3:", precision_at_k(retrieved, relevant, 3))
print("Recall@3:", recall_at_k(retrieved, relevant, 3))
print("RR:", reciprocal_rank(retrieved, relevant))
```

计算 MRR 时，对测试集每个问题计算 RR，再求平均。评估时要确保 ID 对齐，且相关性标注与当前知识库版本一致。

## 九、检索评估与答案评估要区分

检索指标不能完整代表最终 RAG 质量。

### 检索层

关注：
- Recall@K：相关证据是否找全。
- Precision@K：候选结果是否足够相关。
- MRR / nDCG：相关内容是否排在前面。

### 生成层

关注：
- Faithfulness（忠实度）：答案是否有检索上下文支持。
- Answer Relevance（答案相关性）：回答是否真正回应问题。
- Correctness（正确性）：答案是否符合可信标准答案或事实。
- Citation Accuracy（引用准确性）：引用是否确实支持对应结论。

这些生成指标通常需要标准答案、人工评审或专门评估器。LLM-as-a-Judge 可以辅助评估，但不能完全替代人工抽检，尤其是高风险业务。

## 十、推荐的 RAG 优化顺序

建议按照从数据质量到排序质量的顺序排查：

1. 检查文档解析是否完整，表格、标题和页码是否丢失。
2. 检查 Chunk 是否保留完整语义和必要上下文。
3. 固定测试集，先测量当前检索基线。
4. 调整 Top-K 和阈值，观察 Precision、Recall 和上下文长度。
5. 对精确编号、型号、错误码等场景加入 BM25。
6. 使用 RRF 等方法融合向量与关键词检索结果。
7. 在候选数量较多时加入 Reranker。
8. 再评估生成答案的忠实度、正确性和引用质量。

每次尽量只改变一个主要变量，并记录实验配置、数据集版本、模型版本和指标结果。否则无法判断效果变化究竟来自哪里。

## 十一、工程注意事项

- **模型一致性**：入库与查询的 Embedding 模型、预处理和向量维度必须兼容。
- **分数含义**：不要混淆 similarity、distance、BM25 score 和 reranker score。
- **权限过滤**：先根据可信身份计算授权范围，再在检索阶段过滤；不能只依赖 Prompt。
- **数据版本**：文档更新后，评估集和索引都应能追踪版本。
- **成本与延迟**：Hybrid Search 和 Rerank 会增加计算成本，应监控延迟和吞吐量。
- **无结果处理**：当没有足够证据时，应允许系统拒答或请求补充信息。
- **测试覆盖**：评估集应覆盖常见问题、精确编号、同义改写、跨段落问题、无答案问题和权限边界问题。

## 十二、课后练习

### 练习一：Chunk 参数实验

准备一份业务文档，使用至少三组 Chunk Size / Overlap 配置。记录每组的 Chunk 数量、Recall@3、Precision@3，并分析边界切分是否影响结果。

### 练习二：向量检索与 BM25 对比

准备至少 10 个 Chunk 和 5 个问题，其中包含语义改写问题、精确编号问题。分别运行向量检索和 BM25，比较它们各自擅长和容易失败的场景。

### 练习三：实现 Hybrid Search

分别获取向量检索和 BM25 的排名列表，使用 RRF 合并结果，输出融合后的前 5 个 Chunk ID。

### 练习四：加入 Reranker

对混合检索产生的候选结果执行 Cross-Encoder 重排序。比较 Rerank 前后的排序，并分析模型耗时。

### 练习五：建立评估集

至少准备 10 条问题，为每条问题标注相关 Chunk ID，计算 Precision@3、Recall@3 和 MRR。记录优化前后的指标变化。

## 十三、本课总结

本课需要掌握的核心知识：

1. Chunking 决定检索粒度，必须结合文档结构和实验优化。
2. Top-K 决定候选数量，阈值负责过滤低相关候选；两者都需要校准。
3. Dense Retrieval 擅长语义匹配，BM25 擅长精确词项匹配。
4. Hybrid Search 融合不同检索方式，RRF 可以按排名融合结果。
5. Rerank 对初步召回的候选进行更精细排序，Cross-Encoder 通常更准确但成本更高。
6. Precision@K、Recall@K、MRR 和 nDCG 用于评估检索质量。
7. 检索评估与答案生成评估是不同层次，不能用一个指标替代全部质量判断。

## 十四、下一课预告

**第二十课：PostgreSQL 数据库基础。**

按照调整后的路线，下一阶段开始系统学习 PostgreSQL，为后续 pgvector 做准备。将涉及关系型数据库核心概念、SQL、表设计、主键与外键、索引、事务，以及 Python 应用如何连接和操作 PostgreSQL。
