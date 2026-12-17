# AI职业升级路线·第七课：GPT的训练与推理机制

> 本课主线：理解 GPT 如何通过 Next Token Prediction 学习语言，以及训练完成后如何通过自回归生成、KV Cache 和解码策略生成文本。本课继续聚焦大语言模型本身，不提前进入 RAG、Agent 或应用开发。

## 学习路线定位

- 第三课：神经网络基础
- 第四课：神经网络训练与反向传播
- 第五课：RNN、Attention、Transformer、GPT
- 第六课：Transformer 内部结构
- **第七课：GPT 的训练与推理机制**
- 第八课预告：预训练、监督微调与对齐

## 一、训练与推理是两个不同阶段

**Training（训练）**：模型根据训练文本做预测，计算损失，通过反向传播和优化器更新参数。

```text
训练文本 → Tokenizer → Input / Target
         → Embedding + Transformer
         → Logits → Loss
         → Backpropagation → Optimizer 更新参数
         ↺ 重复
```

**Inference（推理）**：使用训练好的参数，根据用户输入生成内容。普通推理通常不更新模型参数。

```text
用户输入 → 预测下一个 Token → 选择 Token
         → 追加到上下文 → 继续预测
```

核心区别：训练通过损失和梯度学习参数；推理使用已有参数计算输出。执行预测计算不等于正在训练。

## 二、GPT 如何构造训练数据？

假设文本经过 Tokenizer 后得到：

```text
[我] [喜欢] [学习] [人工智能]
```

为方便说明，这里把每个词当作一个 Token，真实 Tokenizer 的切分粒度可能不同。

GPT 的训练目标是：给定前面的 Token，预测下一个 Token。

| 输入（Input） | 预测目标（Target） |
|---|---|
| 我 | 喜欢 |
| 我 喜欢 | 学习 |
| 我 喜欢 学习 | 人工智能 |

也可以一次构造错位一位的序列：

```text
原始序列：[我] [喜欢] [学习] [人工智能]
模型输入：[我] [喜欢] [学习]
训练标签：[喜欢] [学习] [人工智能]
```

若输入为 \(X=[x_1,x_2,\ldots,x_n]\)，目标序列就是向后错开一个位置：

\[
Y=[x_2,x_3,\ldots,x_{n+1}]
\]

实际训练通常一次处理一段序列，并在所有有效预测位置上计算损失，而不是每次只输入一个前缀。

### 2.1 Cross Entropy Loss

假设某位置正确答案是“喜欢”，模型给它的概率为 0.70：

\[
L=-\log P(\text{喜欢})=-\log(0.70)\approx0.357
\]

如果正确答案概率只有 0.01：

\[
L=-\log(0.01)\approx4.605
\]

正确答案概率越低，损失通常越大。整段序列常见的平均损失形式：

\[
L=-\frac{1}{N}\sum_{t=1}^{N}\log P(x_{t+1}\mid x_1,\ldots,x_t)
\]

N 是参与损失计算的有效位置数量。训练通过降低损失，让模型更好地预测下一个 Token。

## 三、Causal Mask：为什么不能偷看未来？

GPT 训练时可以一次处理整段序列，但每个位置不能看到它后面的 Token，否则就相当于偷看答案。

例如：

```text
位置：  1     2     3       4
Token：[我] [喜欢] [学习] [AI]
```

| 预测位置 | 允许访问 | 屏蔽 |
|---|---|---|
| 1 | 我 | 喜欢、学习、AI |
| 2 | 我、喜欢 | 学习、AI |
| 3 | 我、喜欢、学习 | AI |
| 4 | 我、喜欢、学习、AI | 无 |

允许访问矩阵：

\[
M=
\begin{bmatrix}
1&0&0&0\\
1&1&0&0\\
1&1&1&0\\
1&1&1&1
\end{bmatrix}
\]

1 表示允许访问，0 表示屏蔽。实际 Attention 中，屏蔽位置通常会在 Softmax 前加上负无穷（或足够大的负数），使其权重变为 0：

\[
Attention(Q,K,V)=softmax\left(\frac{QK^T}{\sqrt{d_k}}+M\right)V
\]

**Causal Mask 解决的是信息可见性问题，不是让模型逐个 Token 执行计算。** 所有位置仍可在一次训练前向传播中并行计算，因为每个位置只访问允许看到的前缀。

## 四、Teacher Forcing：训练和生成为什么不同？

### 4.1 训练时使用真实历史 Token

训练文本：

```text
我 喜欢 学习 AI
```

模型输入为“我、喜欢、学习”，目标为“喜欢、学习、AI”。模型预测“AI”时，历史中的“喜欢”“学习”来自真实训练数据，而不是模型前面刚预测出来的结果。这种方式称为 **Teacher Forcing**。

### 4.2 推理时使用模型自己生成的 Token

用户输入“我喜欢”，模型预测“学习”，再追加到上下文：

```text
我喜欢 → 预测“学习”
我喜欢学习 → 继续预测
```

| 对比 | Teacher Forcing 训练 | 自回归推理 |
|---|---|---|
| 历史 Token 来源 | 训练数据中的真实 Token | Prompt 和模型生成的 Token |
| 是否有标准答案 | 有 | 通常没有 |
| 是否更新参数 | 是 | 普通推理通常否 |
| 多位置计算 | 可配合 Causal Mask 并行 | 常规生成逐步进行 |

训练时模型看到的历史通常正确，推理时却可能看到自己生成的错误 Token。前面生成的错误可能影响后续内容，这种训练与推理输入分布差异常称为 **Exposure Bias（暴露偏差）**。

## 五、训练阶段完整流程

```text
训练语料 → Tokenizer → Token IDs
         → 构造 Input / Target（错位一位）
         → Embedding + 位置机制
         → Transformer Blocks（Causal Mask）
         → Logits → Cross Entropy Loss
         → Backpropagation → Optimizer 更新参数
         ↺ 重复
```

### 5.1 Batch 与 Epoch

- **Batch**：一次送入模型处理的一批样本或序列。
- **Batch Size**：一个 Batch 中的样本数量（实际实现也可能按 Token 数组织）。
- **Sequence Length**：每条序列包含的 Token 数量。
- **Epoch**：完整遍历一次训练数据集。

例如训练集有 100 万条样本，Batch Size 为 1000，粗略来说完整遍历一次需要约 1000 个 Batch。实际大模型训练还会涉及数据打包、梯度累积、分布式训练和学习率调度。

### 5.2 参数更新

回顾第四课：
1. Forward：计算预测结果。
2. Loss：衡量预测与目标的差距。
3. Backward：计算损失对参数的梯度。
4. Optimizer：根据梯度更新参数。

简化更新公式：

\[
\theta_{new}=\theta_{old}-\eta\nabla_\theta L
\]

\(\theta\) 是模型参数，\(\eta\) 是学习率，\(\nabla_\theta L\) 是损失对参数的梯度。模型通过训练数据反复调整参数，以改善预测目标。

## 六、推理阶段：Autoregressive Generation

**自回归生成**意味着模型生成一个 Token 后，将它追加到上下文，再预测下一个 Token。

```text
Prompt：今天的天气
       ↓ 预测“很”
上下文：今天的天气很
       ↓ 预测“不错”
上下文：今天的天气很不错
       ↓ 继续生成，直到结束
```

训练时整段正确文本已经存在，因此多个位置可以并行计算。推理时后一个 Token 依赖前一个新生成的 Token，因此常规自回归生成需要按顺序进行。

## 七、KV Cache：为什么推理需要缓存？

### 7.1 回顾 Q、K、V

- Q（Query）：当前位置想查询什么信息。
- K（Key）：各位置提供什么匹配线索。
- V（Value）：各位置提供什么内容信息。

每一层 Attention 都会计算 K 和 V。已经处理过的历史 Token 的 K、V，在模型参数、位置等条件不变时可以复用。

### 7.2 没有 KV Cache

已有 Token 1、2、3，要生成 Token 4。如果没有缓存，模型可能需要重新计算历史 Token 的 K、V。生成 Token 5 时，又会重复处理更长的历史。

### 7.3 有 KV Cache

```text
处理 Token 1、2、3 → 缓存历史 K、V
生成 Token 4       → 只计算新 Token 4 的 K、V，追加缓存
生成 Token 5       → 只计算新 Token 5 的 K、V，继续追加
```

KV Cache 缓存的是每一层 Attention 中历史 Token 对应的 Key 和 Value 张量，不是最终生成文本。

多层模型中，每一层都有自己的缓存：

```text
第 1 层：历史 Token 的 K、V
第 2 层：历史 Token 的 K、V
...
第 N 层：历史 Token 的 K、V
```

**收益**：减少自回归生成时对历史 Token 的 K、V 的重复计算。  
**代价**：占用显存或其他内存，大小受 Batch Size、上下文长度、层数、KV Head 数量和数据精度等影响。

KV Cache 是用内存换计算效率。新 Token 仍然需要与缓存中的历史 K、V 计算注意力，并不是完全不再处理历史上下文。

## 八、Temperature：控制概率分布的尖锐程度

模型输出 Logits 后，通过 Softmax 得到概率。Temperature 调整概率分布：

\[
P_i=\frac{\exp(z_i/T)}{\sum_j\exp(z_j/T)}
\]

- \(z_i\)：Token 的 Logit。
- \(T\)：Temperature。
- \(P_i\)：调整后的概率。

一般来说：
- T 较低：分布更尖锐，高概率 Token 更占优势，输出通常更稳定。
- T = 1：不改变原始 Logits 的温度尺度。
- T 较高：分布更平坦，低概率 Token 获得更多机会，输出通常更多样。
- T 趋近于 0：常见实现中趋向选择最高 Logit 的 Token。

Temperature 不会让模型知识变多，也不会提升模型本身的推理能力；它主要改变生成时的选择分布。

## 九、Top-k：只在排名靠前的 K 个 Token 中采样

假设概率如下：

| Token | 概率 | 排名 |
|---|---:|---:|
| A | 0.40 | 1 |
| B | 0.25 | 2 |
| C | 0.18 | 3 |
| D | 0.10 | 4 |
| E | 0.07 | 5 |

若 Top-k = 3，只保留 A、B、C，排除 D、E，再对保留概率重新归一化并采样。

Top-k 的优点是简单直观；局限是候选数量固定，模型非常确定或非常不确定时，固定 K 未必都合适。

## 十、Top-p：根据累计概率动态筛选

Top-p 又叫 Nucleus Sampling（核采样）。它保留累计概率达到 p 所需的最小候选集合。

| Token | 概率 | 累计概率 |
|---|---:|---:|
| A | 0.40 | 0.40 |
| B | 0.25 | 0.65 |
| C | 0.18 | 0.83 |
| D | 0.10 | 0.93 |
| E | 0.07 | 1.00 |

若 Top-p = 0.80，则保留 A、B、C，因为前三个 Token 的累计概率达到 0.83，已经超过 0.80。

| 对比 | Top-k | Top-p |
|---|---|---|
| 筛选依据 | 候选数量 | 累计概率 |
| 集合大小 | 固定 K（不超过词表大小） | 动态变化 |
| 示例 | K = 40 | p = 0.9 |

Top-k 限定候选数量；Top-p 根据概率分布动态决定候选集合大小。不同推理框架的 Temperature、Top-k、Top-p 执行顺序可能不同。

## 十一、生成参数如何配合？

概念上可以这样理解：

```text
模型输出 Logits
      ↓
Temperature 调整概率分布
      ↓
Top-k / Top-p 筛选候选 Token
      ↓
根据概率采样
      ↓
选出下一个 Token
```

实际系统可能调整执行顺序，也可能只启用部分策略。

一般性经验（不是固定规则）：
- 代码、事实性回答：通常偏向低随机性，重视稳定和一致。
- 创意写作、头脑风暴：可以适当提高随机性，增加表达多样性。
- 严格格式输出：通常需要更稳定的解码策略，并结合格式约束。

这些参数只能影响生成方式，不能保证事实正确，也不能替代模型能力。

## 十二、训练与推理对比

| 维度 | Training | Inference |
|---|---|---|
| 目的 | 学习模型参数 | 使用模型生成结果 |
| 输入 | 训练数据 | 用户 Prompt 和已生成内容 |
| 历史上下文 | 通常来自真实训练文本 | 来自 Prompt 和模型生成结果 |
| 预测目标 | 有训练标签 | 通常没有已知正确答案 |
| Causal Mask | 防止访问未来 Token | 保持自回归因果约束 |
| Loss | 计算 | 普通生成不需要 |
| Backpropagation | 是 | 否 |
| 参数更新 | 是 | 通常否 |
| 多位置计算 | 可以并行 | 常规生成逐步进行 |
| KV Cache | 通常不是核心机制 | 常用于加速生成 |

两个易混淆点：
1. Teacher Forcing 不代表训练时一次只预测一个 Token；训练可以在一次前向传播中预测多个位置。
2. 推理逐 Token 生成时，每一步仍需执行 Transformer 计算；KV Cache 用于避免重复计算历史 K、V。

## 十三、从第三课到第七课的知识串联

### 训练路径

```text
训练语料 → Tokenizer → Token IDs
         → Input / Target（错位一位）
         → Embedding → Transformer Blocks（Causal Mask）
         → Logits → Cross Entropy Loss
         → Backpropagation → Optimizer 更新参数
```

### 推理路径

```text
用户 Prompt → Tokenizer → Token IDs
            → Transformer Blocks（使用 KV Cache）
            → Logits → Temperature / Top-k / Top-p
            → 采样得到 Token → 追加上下文，继续生成
```

- 第三、四课：理解模型参数如何通过训练得到优化。
- 第五、六课：理解 GPT 使用什么架构完成预测。
- 第七课：理解训练目标、因果约束和推理生成机制。

## 十四、本课总结

1. **Next Token Prediction**：根据前文预测下一个 Token。
2. **Input / Target**：训练标签通常是输入序列向后错开一个位置。
3. **Causal Mask**：屏蔽未来 Token，避免偷看答案。
4. **Teacher Forcing**：训练时使用真实历史 Token 作为上下文。
5. **Autoregressive Generation**：推理时使用模型自己生成的 Token 继续预测。
6. **Training vs Inference**：训练更新参数，普通推理使用固定参数。
7. **KV Cache**：缓存历史 Token 的 Key 和 Value，减少重复计算。
8. **Temperature**：调整概率分布的尖锐程度。
9. **Top-k**：只在概率排名靠前的 K 个 Token 中采样。
10. **Top-p**：根据累计概率动态确定候选 Token 集合。

## 十五、课后练习

尝试不看正文回答：

1. GPT 为什么可以通过预测下一个 Token 来训练？
2. 为什么训练输入和 Target 通常只相差一个 Token？
3. Causal Mask 的作用是什么？
4. 为什么训练时可以并行预测多个位置，而推理时通常逐个生成？
5. Teacher Forcing 和自回归生成有什么区别？
6. KV Cache 缓存什么？它解决什么性能问题？
7. KV Cache 为什么会占用显存？
8. Temperature 越高，生成结果通常有什么变化？
9. Top-k 和 Top-p 的筛选逻辑有什么区别？
10. 为什么普通推理不需要反向传播？

### 动手练习：模拟一次生成

假设当前上下文为 `我 喜欢`，模型给出下一个 Token 的概率：

| Token | 概率 |
|---|---:|
| 学习 | 0.50 |
| 编程 | 0.30 |
| 运动 | 0.15 |
| 睡觉 | 0.05 |

请回答：
1. Greedy Decoding（贪心解码）会选择哪个 Token？
2. Top-k = 2 时，候选集合是什么？
3. Top-p = 0.8 时，候选集合是什么？
4. 如果生成“学习”，下一轮上下文是什么？
5. 下一轮推理时，KV Cache 能避免什么重复计算？

## 十六、下一课预告

第八课：**预训练、监督微调与对齐——一个基础语言模型如何变成可对话的助手？**

重点内容：
- Pre-training（预训练）：模型如何从海量文本中学习语言规律。
- Fine-tuning（微调）：为什么需要针对特定任务继续训练。
- SFT（监督微调）：如何让模型学会按照指令回答。
- Instruction Tuning（指令微调）：普通文本预测模型如何变成指令跟随模型。
- RLHF（基于人类反馈的强化学习）：人类偏好如何影响模型输出。
- DPO：如何通过偏好数据优化模型行为。

学习路线保持不变：先理解大语言模型本身，再逐步进入模型适配、应用开发和 Agent 工程。
