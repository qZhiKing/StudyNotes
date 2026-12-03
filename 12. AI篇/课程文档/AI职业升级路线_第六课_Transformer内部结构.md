# AI 职业升级路线 · 第六课：深入拆解 Transformer 内部结构

## 本课目标

第五课我们已经理解了 GPT 的整体流程：Tokenizer 将文本切成 Token，Embedding 将 Token ID 转成向量，位置机制提供位置信息，Transformer 处理上下文，最后通过 LM Head 预测下一个 Token。

本课拆解 Transformer 内部的五个核心组件：
1. Multi-Head Attention（多头注意力）
2. Feed Forward Network / MLP（前馈网络）
3. Residual Connection（残差连接）
4. Layer Normalization（层归一化）
5. Transformer Block（完整结构与多层堆叠）

---

## 一、Transformer Block 全貌

以常见的 GPT 类 Decoder、Pre-Norm 结构为例：

```text
输入隐藏状态 X
      │
      ├──────────────────────────────┐
      ▼                              │
 LayerNorm / RMSNorm                 │
      ▼                              │
 Causal Multi-Head Self-Attention    │
      │                              │
      └──────────── Add ◄────────────┘
                     │
                     ▼
             中间表示 H
      │              │
      ├──────────────┼───────────────┐
      ▼              │               │
 LayerNorm / RMSNorm │               │
      ▼              │               │
      MLP            │               │
      │              │               │
      └──────────── Add ◄────────────┘
                     │
                     ▼
                 输出 Y
```

两个核心分工：
- Attention 负责 Token 之间的信息交互。
- MLP 负责对每个 Token 已经获得的特征进行非线性加工。
- 残差连接和归一化帮助深层网络稳定训练。

实际模型的具体实现可能不同，例如归一化类型、注意力变体、激活函数和偏置设置等。

## 二、Multi-Head Attention：多头注意力

### 2.1 回顾 Self-Attention

例如句子：

> 小明把苹果放进书包，因为它很重。

模型处理“它”时，需要结合上下文判断它更可能指什么。Self-Attention 会根据当前位置与其他位置的相关程度，给上下文位置分配权重，再聚合它们的信息。

核心公式：

\[
Attention(Q,K,V)=softmax\left(\frac{QK^T}{\sqrt{d_k}}+M\right)V
\]

- **Q（Query）**：当前位置正在查询什么信息。
- **K（Key）**：每个位置提供什么匹配线索。
- **V（Value）**：每个位置实际提供的内容表示。
- \(d_k\)：Key 的维度，缩放点积以控制数值尺度。
- M：掩码矩阵。因果语言模型会屏蔽未来 Token。

### 2.2 为什么需要多个头？

语言中存在多种关系：语法关系、指代关系、语义关系、位置关系等。多头注意力让模型能够在多个不同的特征子空间中并行计算注意力，再融合结果。

不要把“某个头一定负责语法、另一个头一定负责指代”当作固定规则。不同头可能形成某些倾向，但并没有人为指定的固定职责。

### 2.3 多头注意力如何计算？

输入隐藏状态：

\[
X\in\mathbb{R}^{n\times d_{model}}
\]

每个头拥有自己的投影矩阵：

\[
Q_i=XW_i^Q,\quad K_i=XW_i^K,\quad V_i=XW_i^V
\]

每个头独立计算：

\[
head_i=Attention(Q_i,K_i,V_i)
\]

再拼接所有头，并通过输出投影：

\[
MultiHead(X)=Concat(head_1,\ldots,head_h)W^O
\]

### 2.4 维度示例

假设：
- 隐藏维度 \(d_{model}=768\)
- 注意力头数 \(h=12\)
- 每个头维度 \(d_{head}=64\)

因为 \(12\times64=768\)，每个头在 64 维空间中计算注意力，最终拼接回 768 维，再经过输出投影。

**多头切分的是特征维度，不是 Token 序列。** 12 个头不代表 12 个 Token，也不是把句子分成 12 段。

一句话：多头注意力就是多个注意力子空间并行提取上下文信息，再融合为统一表示。

## 三、Feed Forward Network：MLP 做什么？

Attention 解决“从上下文哪里获取信息”；MLP 则对聚合后的特征做进一步加工。

### 3.1 经典 FFN 结构

经典 Transformer FFN 通常由两层线性变换和一个激活函数组成：

\[
FFN(x)=W_2\,\sigma(W_1x+b_1)+b_2
\]

示意：

```text
输入 768 维
   ↓ Linear
中间层 3072 维
   ↓ GELU 激活
中间表示 3072 维
   ↓ Linear
输出 768 维
```

3072 是示意值，经典配置常将中间维度设置为隐藏维度的约 4 倍，但现代模型可能采用其他宽度或结构。

### 3.2 激活函数为什么重要？

如果连续堆叠的只是线性变换，它们可以合并成一个线性变换，表达能力会受限。GELU、ReLU、SiLU 等激活函数引入非线性，使 MLP 能学习更复杂的特征组合。

一些现代 GPT 类模型使用 SwiGLU 等门控结构，不完全等同于经典的 Linear + GELU，但同样用于增强特征变换能力。

### 3.3 为什么说 MLP 是逐 Token 处理？

设序列表示为 \(X\in\mathbb{R}^{n\times d_{model}}\)，MLP 对每个位置应用相同函数：

\[
Y_t=FFN(X_t)
\]

每个 Token 的输入不同，但共享同一套网络参数。各位置可以并行计算，MLP 本身通常不会像 Attention 那样直接读取其他 Token 的向量。

| 组件 | 主要作用 | 是否直接混合不同 Token 的信息 |
|---|---|---|
| Self-Attention | 聚合上下文信息 | 是 |
| MLP / FFN | 非线性加工当前 Token 的特征 | 通常不是 |

## 四、Residual Connection：残差连接

残差连接的核心公式：

\[
y=x+F(x)
\]

子层计算出 \(F(x)\)，但不直接用它替换输入，而是将结果与原输入相加。

```text
输入 x ─────────────────┐
   │                    │
   ▼                    │
子层 F(x)               │
   │                    │
   └──────────┬─────────┘
              ▼
           x + F(x)
              │
              ▼
             输出
```

直观理解：输入中可能已经有有用信息，子层只需学习如何补充或调整，而不必每层都从头重建全部表示。

它有两个重要作用：
1. 保留信息通路：输入可以通过跳跃连接传递到后续层。
2. 改善梯度传播：反向传播时，梯度可以沿恒等路径传播，降低深层网络优化难度。

从公式看：

\[
y=x+F(x)
\]

\[
\frac{\partial y}{\partial x}=1+\frac{\partial F(x)}{\partial x}
\]

其中的恒等项 1 提供了直接的梯度路径。残差连接并不能解决所有梯度问题，但它是深层网络的重要设计。

## 五、Layer Normalization：层归一化

网络不同层的数值分布可能存在差异。LayerNorm 对单个 Token 的特征维度进行归一化，帮助控制数值尺度。

对于向量 \(x=[x_1,\ldots,x_d]\)，先计算均值与方差：

\[
\mu=\frac{1}{d}\sum_{i=1}^{d}x_i
\]

\[
\sigma^2=\frac{1}{d}\sum_{i=1}^{d}(x_i-\mu)^2
\]

再标准化并通过可学习参数缩放、平移：

\[
LayerNorm(x)=\gamma\frac{x-\mu}{\sqrt{\sigma^2+\epsilon}}+\beta
\]

- \(\gamma\)：可学习的缩放参数。
- \(\beta\)：可学习的偏移参数。
- \(\epsilon\)：防止分母为零的小常数。

### 5.1 LayerNorm 与 BatchNorm

| 对比 | BatchNorm | LayerNorm |
|---|---|---|
| 统计维度 | 通常使用 Batch 中样本的统计量 | 单个样本 / Token 的特征维度 |
| 对 Batch 大小的依赖 | 较明显 | 不依赖 Batch 内其他样本 |
| 常见应用 | CNN 等视觉网络 | Transformer 中广泛使用 |

语言模型训练与推理时 Batch 大小可能不同，LayerNorm 这种不依赖 Batch 统计量的方法适合 Transformer。

### 5.2 Pre-LN 与 Post-LN

**Post-LN：先执行子层，再残差相加，最后归一化。**

\[
y=LN(x+F(x))
\]

```text
x → 子层 F(x) → Add(x) → LayerNorm → 输出
```

**Pre-LN：先归一化，再执行子层，最后与原输入相加。**

\[
y=x+F(LN(x))
\]

```text
x → LayerNorm → 子层 F(x) → Add(x) → 输出
```

Pre-LN 保留更直接的残差路径，深层 Transformer 训练时通常更容易稳定。现代 GPT 类模型常使用 Pre-LN 或其变体，也可能采用 RMSNorm。

### 5.3 RMSNorm 是什么？

RMSNorm（均方根归一化）是一种简化的归一化方式，主要根据向量均方根进行缩放，不像标准 LayerNorm 那样先减去均值。

\[
RMSNorm(x)=\frac{x}{\sqrt{\frac{1}{d}\sum_i x_i^2+\epsilon}}\odot\gamma
\]

它计算相对简单，已被许多现代语言模型采用。

## 六、组合成完整 Transformer Block

以常见的 Pre-Norm Decoder Block 为例：

\[
H=X+Attention(LN(X))
\]

\[
Y=H+MLP(LN(H))
\]

其中 Attention 是带因果掩码的多头自注意力。

```text
                 输入 X
                   │
          ┌────────┴────────┐
          │                 │
          │             LayerNorm
          │                 │
          │        Causal Multi-Head
          │          Self-Attention
          │                 │
          └─────── Add ◄────┘
                   │
                   ▼
              中间表示 H
          ┌────────┴────────┐
          │                 │
          │             LayerNorm
          │                 │
          │              MLP
          │                 │
          └─────── Add ◄────┘
                   │
                   ▼
                 输出 Y
```

这一层做两轮处理：
1. Attention 子层：让 Token 从上下文中聚合信息。
2. MLP 子层：对每个 Token 的特征做非线性变换。

每个子层都配有残差连接；Pre-Norm 结构会在子层计算前做归一化。

## 七、跟踪一个 Token：它如何逐层变化？

假设输入：

> 小猫坐在垫子上，因为它很舒服。

关注“它”这个 Token：

1. **Embedding 阶段**：它先获得一个初始向量，位置机制同时提供位置信息。
2. **Attention 阶段**：它可以根据上下文相关性，聚合“小猫”“垫子”等位置的信息。
3. **MLP 阶段**：对聚合后的特征进行非线性加工。
4. **残差与归一化**：保留原表示的信息通路，并控制数值尺度。
5. **后续 Block**：重复上述处理，让该 Token 的隐藏表示持续融入上下文信息。

不能简单说某一层就“确定”了它的指代对象。模型通过多层计算形成上下文相关表示，最终在预测任务中利用这些表示。

## 八、为什么要堆叠很多层？

```text
Token Embedding
      ↓
Transformer Block 1
      ↓
Transformer Block 2
      ↓
Transformer Block 3
      ↓
      ...
      ↓
Transformer Block N
      ↓
最终隐藏状态
```

单层完成一次上下文交互和特征加工；多层堆叠让模型进行多轮处理。较低层可能更容易学习局部模式，中间层组合更复杂的关系，高层表示可能更适合训练目标。

这只是概括性的理解，不代表每层有固定职责。不能断言某一层只负责语法、另一层只负责逻辑。

## 九、从隐藏状态到下一个 Token

Transformer Block 输出的是隐藏状态，不是直接输出文本。

语言模型通常将最终隐藏向量映射到词表维度：

\[
logits=hW_{vocab}^T
\]

再通过 Softmax 转成概率：

\[
P(token_i)=\frac{e^{logit_i}}{\sum_j e^{logit_j}}
\]

随后使用贪心选择、采样、Top-k 或 Top-p 等解码策略选择下一个 Token。

```text
输入 Token
   ↓
Embedding + 位置相关信息
   ↓
N 层 Transformer Block
   ↓
最终隐藏状态
   ↓
LM Head
   ↓
Logits
   ↓
Softmax
   ↓
下一个 Token 概率分布
   ↓
解码策略选择 Token
```

因此，隐藏状态不等于输出文本；它还要经过输出投影和解码过程。

## 十、从前端开发角度建立工程类比

| Transformer 概念 | 工程类比 |
|---|---|
| Token Embedding | 将原始输入转换为可计算的数据表示 |
| Attention | 从上下文中检索当前步骤需要的信息 |
| Multi-Head Attention | 并行从多个视角检索和汇总信息 |
| MLP | 对当前数据做特征变换和加工 |
| Residual Connection | 保留原始输入，同时叠加本轮处理结果 |
| LayerNorm / RMSNorm | 对数据尺度进行规范化 |
| 多层 Block | 多轮处理与特征提炼 |

这只是帮助建立直觉的类比。Transformer 不是一组手写规则，网络权重是在训练中通过数据和优化算法学习出来的。

## 十一、本课总结

1. Multi-Head Attention：多个注意力头在不同特征子空间中并行聚合上下文。
2. Q/K/V：Query 用于查询，Key 用于匹配，Value 提供被聚合的信息。
3. MLP / FFN：对每个 Token 的特征进行非线性变换，通常不直接混合不同 Token 的信息。
4. Residual Connection：通过 \(x+F(x)\) 保留输入通路，帮助深层网络训练。
5. LayerNorm：在特征维度上归一化，改善训练稳定性。
6. Pre-LN / Post-LN：区别在于归一化位于子层之前还是之后。
7. RMSNorm：一种更简化的归一化方法，常见于现代语言模型。
8. Transformer Block：通常由 Attention、MLP、残差和归一化结构组成。
9. 多层堆叠：让 Token 的隐藏表示经过多轮上下文交互与特征加工。
10. 隐藏状态不是文本：还需经过 LM Head、Logits、Softmax 和解码策略。

## 十二、课后练习

尝试不看正文回答：

1. Multi-Head Attention 为什么比单头注意力更灵活？“多头”切分的是什么？
2. Attention 和 MLP 的核心职责有什么区别？
3. MLP 对每个 Token 独立计算，为什么仍然能处理上下文信息？
4. Residual Connection 的公式是什么？它为什么有助于深层网络训练？
5. LayerNorm 与 BatchNorm 的主要区别是什么？
6. Pre-LN 和 Post-LN 的计算顺序有什么不同？
7. Transformer Block 的输出为什么还不能直接看作下一个 Token？

### 动手练习：画出一个 GPT Block

请自己画出一个 Pre-Norm Transformer Block，并标出：
- 输入隐藏状态 X
- LayerNorm / RMSNorm
- Causal Multi-Head Self-Attention
- 第一次 Residual Add
- 第二次 LayerNorm / RMSNorm
- MLP
- 第二次 Residual Add
- 输出隐藏状态 Y

如果能够独立画出结构，并解释每个组件的作用，就说明已经掌握本课核心内容。

## 十三、下一课预告

第七课可以进一步进入模型训练与推理的工程细节：
- GPT 训练数据如何组织成输入和标签？
- 为什么训练时使用 Causal Mask？
- Teacher Forcing 是什么？
- 训练阶段与推理阶段的计算有什么不同？
- KV Cache 如何减少重复计算？
- Temperature、Top-k、Top-p 如何影响生成结果？

到这里，你已经从“知道 GPT 使用 Transformer”，进一步走到了“理解 Transformer Block 内部如何工作”。
