# 第十一课：模型部署与推理服务

> 第一阶段：AI 理论与模型工程基础  
> 本课目标：理解一个大模型从模型文件到可被业务系统调用的推理服务，需要哪些组件，以及如何通过 HTTP API 将模型能力接入应用。

---

## 一、本课在学习路线中的位置

前面我们学习了神经网络、Transformer、模型训练与对齐、LoRA/QLoRA、量化和推理优化。本课把这些知识连接到实际工程：模型不只是一个文件，还需要推理引擎和服务层，才能稳定地向应用提供能力。

典型调用链路：

```text
Vue / React 前端
       |
       v
业务后端（Node.js / Java / Python）
       |
       v
推理服务（Ollama / vLLM / 其他服务）
       |
       v
模型权重 + Tokenizer
       |
       v
GPU / CPU
```

前端通常不应直接持有生产环境模型服务的密钥，也不应直接暴露内部推理服务地址。推荐由业务后端统一处理鉴权、参数校验、限流、日志和调用转发。

## 二、模型文件：部署时究竟加载什么

常见模型目录可能包含：

```text
my-model/
├── config.json
├── model.safetensors
├── tokenizer.json
├── tokenizer_config.json
├── special_tokens_map.json
└── generation_config.json
```

| 文件 | 主要作用 |
|---|---|
| `config.json` | 模型结构配置，例如层数、隐藏维度、注意力头数等 |
| `model.safetensors` | 模型训练得到的权重参数 |
| `tokenizer.json` | Tokenizer 的词表及分词规则等信息 |
| `tokenizer_config.json` | Tokenizer 的相关配置 |
| `special_tokens_map.json` | 特殊 Token 的映射信息 |
| `generation_config.json` | 默认生成参数配置 |

不同模型仓库的文件并不完全相同。部署时必须确认模型架构、权重格式、Tokenizer 和推理框架之间兼容。

## 三、模型、推理引擎和推理服务的区别

- **模型（Model）**：模型结构、权重和 Tokenizer 等资源，决定模型学到了什么能力。
- **推理引擎（Inference Engine）**：负责加载模型并执行前向计算、生成 Token、管理显存和优化推理过程。
- **推理服务（Inference Server）**：在推理引擎外提供 HTTP 等接口，让其他应用可以远程调用模型。

可以把它们理解为：模型是被运行的对象，推理引擎负责运行，推理服务负责把运行能力开放给其他系统。

## 四、Ollama：快速运行本地模型

Ollama 面向本地模型运行和管理，适合个人开发、原型验证和本地实验。它封装了模型下载、运行和 API 调用等常见操作。

启动模型后，应用可以通过本地 HTTP 接口与其通信。常见的本地服务地址是：

```text
http://localhost:11434
```

示意调用（具体模型名称和接口参数以所安装版本的文档为准）：

```bash
curl http://localhost:11434/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model": "your-model",
    "messages": [
      {"role": "user", "content": "请介绍一下你自己"}
    ],
    "stream": false
  }'
```

Ollama 的优势是上手简单；如果目标是高并发、GPU 集群化服务或更精细的推理调度，通常还需要评估更专门的推理服务方案。

## 五、vLLM：面向高吞吐推理服务

vLLM 是面向大模型推理和服务的开源框架。它关注吞吐量、显存利用率和并发请求处理。

本阶段需要理解两个关键概念：

1. **PagedAttention**：通过分页式管理 KV Cache，降低显存碎片和连续显存分配压力。
2. **Continuous Batching**：请求可以动态加入和离开批次，不必等所有请求同时开始、同时结束，从而提高 GPU 利用率。

vLLM 可以提供与 OpenAI API 风格兼容的服务接口。兼容意味着客户端调用形式相似，不代表所有模型、参数和高级功能都完全一致。

## 六、Hugging Face Transformers：在代码中加载和调用模型

Transformers 是常见的模型加载、Tokenizer 和生成接口库。它既适合实验，也能作为自定义推理程序的基础。

Python 示例：

```python
from transformers import AutoTokenizer, AutoModelForCausalLM

model_id = "your-model"

tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(model_id)

messages = [
    {"role": "user", "content": "用简单的话解释什么是 Transformer"}
]

prompt = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=True
)
inputs = tokenizer(prompt, return_tensors="pt")
outputs = model.generate(**inputs, max_new_tokens=128)

new_tokens = outputs[0][inputs["input_ids"].shape[1]:]
print(tokenizer.decode(new_tokens, skip_special_tokens=True))
```

注意：实际运行还要考虑模型对应的 Chat Template、设备映射、数据类型、显存容量和模型架构支持情况。示例省略了设备加载和生产级异常处理。

## 七、OpenAI 兼容 API：让业务系统调用模型

许多推理服务提供类似下面的接口：

```text
POST /v1/chat/completions
```

一个典型请求：

```json
{
  "model": "your-model",
  "messages": [
    {"role": "system", "content": "你是一个严谨的技术助手。"},
    {"role": "user", "content": "解释一下 KV Cache。"}
  ],
  "temperature": 0.7,
  "stream": false
}
```

常见字段：

| 字段 | 含义 |
|---|---|
| `model` | 要调用的模型标识 |
| `messages` | 多轮对话消息数组 |
| `temperature` | 采样随机性控制参数 |
| `stream` | 是否使用流式响应 |

典型响应结构（不同服务可能略有差异）：

```json
{
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "KV Cache 用于缓存此前生成过程中的 Key 和 Value。"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 20,
    "completion_tokens": 18,
    "total_tokens": 38
  }
}
```

客户端通常从 `choices[0].message.content` 读取文本；`usage` 可用于统计 Token 消耗，`finish_reason` 可帮助判断生成结束原因。

## 八、前端如何调用：理解请求链路

在开发环境中，前端可以调用自己的业务后端：

```ts
const response = await fetch('/api/chat', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    message: '请解释一下 Transformer',
  }),
})

if (!response.ok) {
  throw new Error(`请求失败：${response.status}`)
}

const data = await response.json()
console.log(data)
```

这里的 `/api/chat` 是业务后端接口，不是模型服务的真实地址。业务后端再携带服务端配置的 API Key，调用模型服务。

**安全原则：不要把生产环境 API Key 写进 Vue 前端代码、环境变量前缀公开变量或浏览器请求中。** 前端构建后的代码和网络请求都可能被用户查看。

## 九、SSE 流式输出

非流式调用通常要等模型生成完成后才返回完整结果。流式调用则会逐步返回内容，前端可以边接收边展示。

典型过程：

```text
用户发送问题
    |
    v
业务后端请求模型（stream=true）
    |
    v
模型逐步生成 Token
    |
    v
服务端以 SSE / 流式数据转发
    |
    v
前端持续读取并追加文本
```

SSE（Server-Sent Events）是一种服务端向客户端持续推送事件的机制。OpenAI 风格接口常以 `data:` 开头的事件块传输增量内容，并可能以特定结束标记表示流结束。

前端需要处理：

- 分块读取：一次网络读取不一定刚好对应一个完整事件。
- 缓冲和解析：需要按协议边界拼接数据，再解析事件。
- 结束标记：识别正常结束。
- 异常和取消：处理断网、服务端错误、用户中止生成等情况。
- 内容追加：将新到达的文本增量追加到当前 assistant 消息中。

不要简单假设每次 `reader.read()` 就是一条完整 JSON 消息。

## 十、部署推理服务时还要考虑什么

| 关注点 | 需要考虑的问题 |
|---|---|
| GPU/显存 | 模型权重、KV Cache 和并发请求是否能放入显存 |
| 并发 | 请求排队、批处理和最大并发量如何设置 |
| 鉴权 | 哪些服务和用户有权调用模型 |
| 限流 | 如何防止单个用户或业务耗尽资源 |
| 超时与取消 | 长请求如何控制，客户端断开后如何处理 |
| 监控 | 延迟、吞吐、错误率、Token 用量和 GPU 利用率 |
| 成本 | GPU 资源、实例数量和请求量如何核算 |
| 版本管理 | 模型、Tokenizer、推理框架和参数如何发布及回滚 |

常见指标包括：

- **TTFT（Time To First Token）**：从请求发出到收到第一个 Token 的时间。
- **TPOT（Time Per Output Token）**：生成阶段平均每个输出 Token 所需时间。
- **Throughput（吞吐量）**：单位时间内处理的请求数或生成的 Token 数。

## 十一、本课重点回顾

1. 模型权重文件本身不是一个可直接供前端调用的服务。
2. 推理引擎负责执行模型推理，推理服务负责对外提供接口。
3. Ollama 适合快速本地运行；vLLM 更关注高吞吐推理服务；Transformers 提供灵活的模型加载与生成接口。
4. OpenAI 兼容 API 让不同模型服务能够采用相似的请求方式，但具体支持能力仍需查看服务文档。
5. 流式输出让用户更早看到生成内容，但客户端必须正确处理数据分块和协议边界。
6. 生产架构应由业务后端保护密钥，并统一负责鉴权、限流、日志和异常处理。

## 十二、练习

### 练习 1：梳理架构

画出一个 Vue 前端通过 Node.js 后端调用 vLLM 服务的架构图，并标注 API Key 应该存放的位置。

### 练习 2：理解请求

阅读一个 OpenAI 兼容 Chat Completions 请求，指出 `model`、`messages`、`temperature` 和 `stream` 各自的作用。

### 练习 3：流式输出

尝试实现一个前端流式读取示例，要求支持增量展示、结束判断和异常处理。注意区分网络读取分块与 SSE 事件边界。

### 练习 4：部署选型

分别说明个人本地实验和面向多用户的推理服务场景下，为什么可能选择不同的部署方案。

---

## 第一阶段结束

至此，第一阶段“AI 理论与模型工程基础”完成。下一阶段进入 AI 应用开发，重点从“理解模型如何工作”转向“如何把模型能力封装成可靠的应用功能”。
