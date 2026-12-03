# AI职业升级路线 · 第五课
# 从神经网络到 Transformer：GPT 是如何诞生的？

## 本课目标
建立从文本输入到 GPT 生成回答的完整认知链：

**文本 → Token → Token ID → Embedding + 位置信息 → Transformer / Attention → 概率分布 → 下一个 Token → 循环生成**

本课学习 RNN、LSTM、Attention、Transformer、Token、Embedding、位置编码、GPT 的 Next Token Prediction，并连接第四课的 Loss、梯度、反向传播和优化器。

## 1. 为什么传统神经网络不容易处理语言？
语言具有顺序性、长距离依赖和上下文歧义。同一个词在不同上下文中可能有不同含义；指代词也可能需要回看较远的内容。模型不仅要处理单词本身，还要利用顺序和上下文关系。

## 2. RNN：循环神经网络
RNN（Recurrent Neural Network）按序处理输入，并将上一时刻的隐藏状态传给下一时刻。概念表达：

\[h_t=f(x_t,h_{t-1})\]

- `x_t`：当前输入
- `h_{t-1}`：上一时刻的隐藏状态
- `h_t`：当前隐藏状态，包含当前输入与此前状态的信息摘要

RNN 的优势是可以处理序列；但它的顺序依赖较强，训练不易充分并行，而且长序列上可能出现梯度消失/爆炸、早期信息难以保留等问题。

## 3. RNN 的局限
### 长距离依赖
当信息需要跨很多时间步传递时，早期内容可能逐渐难以保留或利用。
### 梯度消失
反向传播经过许多时间步时，若连续乘上较小的导数，梯度可能迅速衰减。例如 `0.5^10 ≈ 0.000977`，导致前面部分难以获得有效更新信号。
### 顺序计算
第 t 步通常依赖第 t−1 步的状态，限制了训练时的并行效率。

## 4. LSTM：长短期记忆网络
LSTM（Long Short-Term Memory）是 RNN 的一种改进，通过门控和细胞状态帮助控制信息保留与更新。主要组件：
- **Forget Gate（遗忘门）**：控制旧信息保留多少。
- **Input Gate（输入门）**：控制哪些新信息写入状态。
- **Cell State（细胞状态）**：提供较稳定的信息传递通道。
- **Output Gate（输出门）**：控制当前输出所使用的状态信息。
LSTM 改善了长期依赖学习，但仍有逐步处理序列的依赖，因此并行能力仍受限制。

## 5. Attention：注意力机制
Attention 的核心思想：处理某个位置时，模型可以根据当前需要，动态关注输入序列中其他相关位置，而不只依赖压缩后的单一状态。

例如在“她把书放进包里，因为它很重”这类句子中，模型需要结合上下文推断指代关系。Attention 为不同位置分配不同的关注权重，让相关信息对当前表示贡献更大。

Attention 权重是模型计算出来的相关性分配，并不等同于人类意识或严格的因果解释。

## 6. Self-Attention：自注意力
Self-Attention 是序列内部各位置之间计算关联的机制。每个 Token 会通过可学习的线性变换产生三种向量：
- **Query (Q)**：当前表示用来查询什么信息。
- **Key (K)**：用于与 Query 进行匹配的特征。
- **Value (V)**：被关注位置提供、用于聚合的信息。

经典 Scaled Dot-Product Attention：

\[Attention(Q,K,V)=softmax\left(\frac{QK^T}{\sqrt{d_k}}\right)V\]

理解各部分：
1. `QKᵀ`：计算 Query 与 Key 的匹配分数。
2. `√d_k`：缩放分数，避免数值过大。
3. `Softmax`：把分数转换成非负且总和为 1 的权重。
4. 与 `V` 相乘：按照权重融合各位置的信息。

示例权重 `[2, 1, 0]` 经 Softmax 后约为 `[0.665, 0.245, 0.090]`。这些数字仅用于直观理解，不是实际模型输出。

## 7. Transformer
2017 年论文 *Attention Is All You Need* 提出 Transformer 架构，使用 Attention 建立序列不同位置之间的联系，并更好地利用并行计算。

| 比较 | RNN | Transformer |
|---|---|---|
| 序列处理 | 逐步传递状态 | Attention 计算位置间关联 |
| 长距离联系 | 依赖状态传递 | 可直接建立跨位置关联 |
| 训练并行 | 顺序依赖较强 | 序列训练更易并行化 |
| 主要机制 | Hidden State | Self-Attention |

Transformer 也有成本：经典全量 Self-Attention 的计算和注意力矩阵内存随序列长度呈平方级增长（常说的 `O(n²)`），长上下文仍然昂贵。

### 原始 Transformer 的 Encoder 与 Decoder
- **Encoder**：编码输入、形成上下文表示，常用于理解类任务。
- **Decoder**：根据已有上下文逐步生成输出；原始 Transformer Decoder 使用 Masked Self-Attention，并可通过 Cross-Attention 读取 Encoder 输出。

## 8. GPT：Decoder-only Transformer
GPT 是 Generative Pre-trained Transformer。现代 GPT 类模型通常采用 Decoder-only Transformer：输入 Token 序列，经多层 Transformer Block，输出各位置的下一个 Token 概率分布。

### Causal Masking（因果掩码）
预测某个位置时，模型只能使用当前及此前 Token，不能偷看未来 Token。比如预测“我今天准备”后面的内容时，训练计算会屏蔽未来位置，确保生成符合从左到右的因果顺序。

## 9. Token 与 Tokenizer
Token 是模型处理文本的基本单位。它可能是一个汉字、一个词、词的一部分、标点，或与空格结合的文本片段。Tokenizer 根据模型词表和编码规则将文本切分成 Token。

Token → Token ID（词表编号）例如示意：`我 → 1024`、`今天 → 2048`。这些数字仅为虚构示例。Token ID 是索引，不代表数值大小或语义重要性。

## 10. Embedding（嵌入向量）
Embedding 将 Token ID 映射成模型可计算的向量表示。例如一个编号可查得向量 `[0.21, -0.35, 0.82, 0.17, ...]`。向量维度可能有数百或数千个。各维度通常没有固定的人类标签，而是共同形成模型学到的表示空间。

Embedding 让模型通过数学运算学习语义关联、相似性和上下文模式。Token Embedding 通常是可学习参数，训练时可通过梯度更新。

## 11. Positional Information（位置信息）
Self-Attention 本身不天然知道 Token 的顺序，因此 Transformer 需要位置信息。概念上：

`Input Representation = Token Embedding + Positional Information`

不同架构使用不同位置编码。早期 Transformer 使用 Sinusoidal Positional Encoding；许多现代 GPT 类模型采用 RoPE（Rotary Position Embedding）等方案。后续课程会深入讲解 RoPE。

## 12. Next Token Prediction：GPT 如何生成文本
GPT 将输入转换为 Token 序列，经过 Embedding 与位置信息、多层 Transformer，最后通过输出层得到下一个 Token 的概率分布。模型按解码/采样策略选择一个 Token，将它加入上下文，再预测下一个 Token，持续循环直到结束条件满足。

示意概率（非真实模型结果）：
| 候选 Token | 概率 |
|---|---:|
| 出门 | 0.35 |
| 去 | 0.30 |
| 休息 | 0.15 |
| 工作 | 0.12 |
| 其他 | 0.08 |

模型可能选中“出门”，上下文变成“今天天气很好，我准备出门”，然后再预测下一个 Token。Token 粒度并不总是一个完整词。

## 13. 自回归生成（Autoregressive Generation）
生成不是简单地一次写完所有内容，而是逐步预测：

`上下文 → 预测 Token → 加入上下文 → 再预测 → …`

每生成一个 Token，上下文发生变化，后续分布也会变化。推理系统常使用 KV Cache 缓存此前的 Key/Value，以避免重复计算并提高效率。

## 14. Training 与 Inference 的区别
### Training（训练）
模型在大量文本上学习预测目标 Token。预测概率与目标之间计算 Loss，再通过 Backpropagation 得到梯度，Optimizer 更新模型参数。这个过程正是第四课的机制在大模型规模下的应用。
### Inference（推理）
训练完成后，使用模型生成回答。常规推理使用已经训练好的参数，不会因为每次聊天就自动更新基础模型的 Weight/Bias。产品中可能还包含系统提示、工具调用、检索、上下文管理、路由或后处理，这些不等于基础模型每轮都在训练。

## 15. 泛化与幻觉
模型可能回答训练中未以相同形式出现的问题，因为它学习了语言结构、概念关联和模式，具备一定 **Generalization（泛化）** 能力。但泛化不保证正确，也不意味着模型像人一样理解一切。模型可能生成看似合理但错误的信息，这类现象常被称为 Hallucination（幻觉）。模型表现来自架构、训练数据、目标、参数学习和推理策略等多因素。

## 16. 从输入到输出：完整流程
1. 用户输入 Prompt。
2. Tokenizer：文本拆分为 Token 并转换成 Token ID。
3. Embedding：Token ID 转为向量表示。
4. 加入位置信息。
5. Transformer Blocks：Self-Attention 与其他组件处理上下文。
6. Output Layer：得到下一个 Token 的概率分布。
7. Decoding / Sampling：按生成策略选择 Token。
8. 将新 Token 加入上下文，重复预测，直到生成完成。

## 17. 训练闭环（连接第四课）
训练阶段大致为：

**训练 Token → 前向预测 → Loss → Backpropagation → Gradient → Optimizer 更新参数 → 继续训练**

第四课我们手算了一个小网络的四个参数更新；大语言模型遵循同样的基本学习逻辑，只是参数规模、数据量、计算资源和工程实现复杂得多。

## 18. 本课核心概念
- **RNN**：用隐藏状态逐步处理序列。
- **LSTM**：通过门控机制控制记忆信息。
- **Attention**：动态关注上下文相关信息。
- **Self-Attention**：序列内部不同位置相互计算关联。
- **Transformer**：以 Attention 为核心的序列架构。
- **Token**：文本处理单位。
- **Token ID**：Token 的词表索引。
- **Embedding**：Token 的向量表示。
- **Positional Information**：位置表达。
- **Next Token Prediction**：预测下一个 Token 并逐步生成文本。

## 19. 课后思考题
1. 为什么 RNN 处理长文本时可能难以保留早期信息？Transformer 如何改善这一问题？
2. Attention 与 Self-Attention 有什么区别？Attention 如何帮助上下文建模？
3. Token 与 Token ID 有什么区别？为什么 Token ID 数值大小不代表语义？
4. Embedding 解决了什么问题？为什么不能只使用 Token ID？
5. GPT 为什么可以称为 Next Token Prediction 模型？
6. 训练时更新 Weight，而正常推理时为什么通常不更新？
7. GPT 生成一段文本，是一次性输出，还是逐步预测 Token？

## 20. 本课最重要的认知
现代大语言模型的生成过程并不是神秘的黑盒：文本被拆成 Token，转换成向量并加入位置信息；Transformer 通过 Attention 等组件处理上下文；模型计算下一个 Token 的概率分布，选择 Token 后继续生成。模型在训练阶段通过大量数据、Loss、梯度、反向传播和优化器不断调整参数，逐渐学习语言模式与知识表达。

## 下一课预告：第六课——Transformer 内部结构拆解
- Multi-Head Attention（多头注意力）
- Feed Forward Network / MLP（前馈网络）
- Residual Connection（残差连接）
- Layer Normalization（层归一化）
- Transformer Block 的组成
- 为什么 GPT 堆叠很多层？
- Token 如何经过多层网络形成更复杂的表示？
