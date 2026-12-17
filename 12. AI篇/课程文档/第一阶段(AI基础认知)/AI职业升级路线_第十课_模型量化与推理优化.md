# 第十课：模型量化与推理优化

## 一、模型训练与模型推理

模型训练（Training）通过训练数据、损失函数和反向传播更新参数；模型推理（Inference）使用已经训练好的参数，根据输入生成结果，不再更新模型参数。

大语言模型通常采用自回归生成：每一步预测下一个 Token。推理过程可分为：
- **Prefill**：处理输入提示词，建立上下文表示和 KV Cache。
- **Decode**：逐 Token 生成输出，并将新 Token 的 K/V 追加到缓存。

## 二、为什么推理需要大量显存？

推理显存不只有模型权重，还包括模型权重、KV Cache、激活值和临时张量，以及 CUDA 上下文、工作区和框架运行时开销。

以 70 亿参数模型为例，仅权重的理论存储量：
- FP32：7B × 4 Bytes ≈ 28GB
- FP16/BF16：7B × 2 Bytes ≈ 14GB
- INT8：7B × 1 Byte ≈ 7GB
- INT4：7B × 0.5 Byte ≈ 3.5GB

以上是十进制理论估算，不包含量化元数据、对齐和运行时开销。

## 三、模型量化（Quantization）

量化通过降低模型权重的数值表示精度，减少存储空间，并可能降低部分计算成本。

| 数据类型 | 位数 | 每个参数理论存储空间 |
|---|---:|---:|
| FP32 | 32 bit | 4 Bytes |
| FP16 | 16 bit | 2 Bytes |
| BF16 | 16 bit | 2 Bytes |
| INT8 | 8 bit | 1 Byte |
| INT4 | 4 bit | 0.5 Byte |

### FP16 与 BF16

- FP16：指数位 5 bit，尾数位 10 bit。
- BF16：指数位 8 bit，尾数位 7 bit。

两者都是 16-bit 浮点数。BF16 的数值范围接近 FP32，但有效精度较粗；FP16 的尾数精度更高，但数值范围较小。

### 量化的权衡

量化会引入数值误差。精度越低，通常越节省权重存储空间，但模型效果可能受到影响。实际结果取决于模型、量化算法、硬件和任务，不能简单认为位数越低越好。

### 对称量化与非对称量化

对称量化常以 0 为中心：

\[q = round(x/s)\]

反量化：

\[\hat{x} = q \times s\]

非对称量化增加零点 z：

\[q = round(x/s)+z\]

其中 x 是原始数值，s 是缩放因子，q 是量化整数，z 是零点。

## 四、KV Cache

### 为什么需要 KV Cache？

Self-Attention 使用 Query、Key、Value：

\[Attention(Q,K,V)=Softmax\left(\frac{QK^T}{\sqrt{d_k}}\right)V\]

在自回归生成中，如果每生成一个 Token 都重新计算历史 Token 的 Key 和 Value，会产生重复计算。

KV Cache 将已经计算过的 K 和 V 缓存起来。Prefill 阶段处理输入并建立缓存；Decode 阶段通常只计算新 Token 的 K/V，再追加到缓存中。

**收益：** 减少重复计算，提高逐 Token 解码效率。  
**代价：** 缓存本身占用显存；上下文越长、并发请求越多，KV Cache 通常越大。

### KV Cache 显存估算

常见近似公式：

\[M_{KV}=2 \times L \times B \times S \times H_{kv} \times D_h \times Bytes\]

- L：Transformer 层数；B：Batch Size；S：缓存 Token 数；
- Hkv：Key/Value Head 数量；Dh：每个 Head 的维度；
- Bytes：每个缓存元素占用的字节数；2：分别计算 Key 和 Value。

例：32 层、Batch=1、上下文 4096 Token、32 个 KV Heads、Head Dimension=128、FP16（2 Bytes）：

\[2\times32\times1\times4096\times32\times128\times2\approx 2\text{ GB}\]

采用 GQA 或 MQA 的模型，KV Head 数量可能更少，因此 KV Cache 也会减少。

## 五、推理性能指标

### 延迟（Latency）

一次请求从开始到完成所需的时间。常见指标：
- **TTFT（Time To First Token）**：从请求发出到收到第一个 Token 的时间。
- **TPOT（Time Per Output Token）**：Decode 阶段平均每个输出 Token 所需时间。

简化估算：

\[T \approx TTFT + N \times TPOT\]

例如 TTFT=0.8 秒、TPOT=0.05 秒、输出 100 Token，则约为 5.8 秒。实际还可能有网络、排队和调度开销，统计口径也可能不同。

### 吞吐量（Throughput）

单位时间内系统处理的请求数或生成的 Token 数，常见口径：Requests/s（每秒请求数）和 Tokens/s（每秒生成 Token 数）。吞吐量高不代表单个请求一定更快，系统可能通过批处理提高整体吞吐量。

### 并发数（Concurrency）

系统同时处于处理过程中的请求数量。并发提升可能提高 GPU 利用率，也可能增加显存压力、排队时间和单请求延迟。

## 六、常见推理优化方向

| 技术 | 主要作用 |
|---|---|
| 模型量化 | 减少权重存储和显存占用 |
| KV Cache | 避免重复计算历史 K/V |
| FlashAttention | 优化 Attention 的显存访问和计算效率 |
| PagedAttention | 更高效地管理 KV Cache 内存 |
| Continuous Batching | 动态调度请求，提高 GPU 利用率 |
| Speculative Decoding | 使用 Draft Model 辅助生成，降低部分解码延迟 |

补充理解：
- **FlashAttention**：减少 Attention 中间结果的显存读写，提高计算效率。
- **PagedAttention**：以分页方式管理 KV Cache，减少内存碎片和浪费，是 vLLM 的重要技术之一。
- **Continuous Batching**：允许新请求动态加入调度，不必等待整个批次全部结束。
- **Speculative Decoding**：小模型先预测若干 Token，再由大模型验证；接受多个预测 Token 时可以减少部分逐 Token 解码开销。

## 七、本节总结

1. 推理使用已训练参数生成结果，不再更新模型参数。
2. 推理显存包括模型权重、KV Cache、激活值和运行时开销。
3. 量化降低数值精度，减少权重存储空间，但可能引入精度损失。
4. FP16 与 BF16 同为 16-bit，但数值范围和精度分配不同。
5. KV Cache 缓存历史 K/V，减少重复计算，但会占用显存。
6. TTFT 衡量首 Token 等待时间，TPOT 衡量 Decode 阶段单 Token 时间。
7. 吞吐量衡量单位时间处理能力，并发数衡量同时处理的请求规模。
8. 推理优化需要综合考虑显存、延迟、吞吐量和并发能力。

## 八、本节练习

1. 一个 70 亿参数模型使用 FP16 存储权重，理论上需要多少 GB？改为 INT4 后是多少？
2. FP16 和 BF16 都是 16 bit，它们最大的区别是什么？
3. 为什么 KV Cache 能提高自回归生成效率？它带来了什么资源开销？
4. TTFT 为 1 秒、TPOT 为 0.04 秒，生成 50 Token，按简化公式估算总时间。
5. 一个推理服务有大量用户同时请求，KV Cache 显存压力很大，可以从哪些方向优化？

## 九、下一课预告

**第十一课：模型部署与推理服务。**

将学习：
- 如何在本地或服务器运行开源大模型；
- Hugging Face 模型文件的组成；
- 模型推理框架的作用；
- vLLM、Ollama 等工具的适用场景；
- 如何将模型封装成 HTTP API；
- 如何理解 OpenAI-compatible API。

完成第十一课后，就具备进入第二阶段 AI 应用开发的基础知识。
