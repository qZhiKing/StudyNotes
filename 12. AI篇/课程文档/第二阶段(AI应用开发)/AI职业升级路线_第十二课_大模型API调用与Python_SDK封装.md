# 第十二课：大模型 API 调用与 Python SDK 封装

> 第二阶段 · 第一课｜AI 应用开发｜Python 实战

## 一、本课学习目标

完成本课后，应该能够：

1. 理解大模型 API 的基本组成。
2. 区分 API Key、Base URL、Model、Endpoint。
3. 理解 Chat Completions 的消息结构和请求参数。
4. 使用 Python 原生 HTTP 客户端调用大模型。
5. 使用 OpenAI Python SDK 调用大模型。
6. 解析模型响应和 Token 使用量。
7. 处理常见 API 错误。
8. 封装可复用的 Python `LLMClient`。
9. 理解 Vue 前端与 Python 后端之间的调用关系。

## 二、为什么需要大模型 API？

大模型可以通过 Ollama、vLLM 等推理服务，或云端模型服务对外提供 HTTP API。业务系统通过 HTTP 请求调用这些接口，就能使用模型能力。

典型调用链路：

```text
Vue 前端
  | POST /api/chat
  v
Python + FastAPI 后端
  | POST /v1/chat/completions
  v
大模型 API
  | 返回模型回答
  v
Python 后端 -> Vue 前端
```

本课主要学习 OpenAI 兼容的 Chat Completions API。兼容接口不代表所有厂商支持完全相同的参数和响应字段，实际使用时应以服务商文档为准。

## 三、大模型 API 的四个核心组成

| 概念 | 含义 | 示例 |
|---|---|---|
| API Key | 身份认证凭证 | `sk-xxxx` |
| Base URL | API 服务基础地址 | `https://api.example.com/v1` |
| Model | 指定使用哪个模型 | `gpt-4.1-mini` |
| Endpoint | 具体请求接口路径 | `/chat/completions` |

例如：

```text
Base URL: https://api.example.com/v1
Endpoint: /chat/completions
完整请求地址: https://api.example.com/v1/chat/completions
```

常见请求 Header：

```http
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json
```

### 1. API Key

API Key 是调用模型服务的访问凭证，通常用于识别调用者、验证权限、统计用量、费用结算和访问控制。

**不要把真实 API Key 写在 Vue 前端代码、公开仓库或浏览器可访问的环境变量中。** 应由 Python 后端保存密钥并调用模型。

### 2. Base URL

Base URL 是模型服务的基础地址。切换服务商时，通常需要调整 Base URL、API Key 和模型名称。

### 3. Model

Model 指定实际调用的模型。Base URL 决定请求发送到哪里，Model 决定由哪个模型处理请求。

### 4. Endpoint

本课重点使用：

```text
POST /v1/chat/completions
```

它接收对话消息并生成回答。

## 四、Chat Completions 的消息结构

模型对话 API 通常接收 `messages` 数组，而不是单独的一段字符串：

```json
{
  "model": "gpt-4.1-mini",
  "messages": [
    {"role": "system", "content": "你是一个专业的 Python 助手"},
    {"role": "user", "content": "什么是 Python？"}
  ]
}
```

常见角色：

| Role | 含义 | 作用 |
|---|---|---|
| system | 系统消息 | 定义模型行为和规则 |
| user | 用户消息 | 用户输入的问题 |
| assistant | 助手消息 | 模型之前生成的回答 |

### 多轮对话的本质

对于无状态的 Chat Completions 请求，应用需要在后续请求中重新提供必要的历史消息。模型不会因为上一次请求就自动记住所有对话。

```json
[
  {"role": "user", "content": "Python 是什么？"},
  {"role": "assistant", "content": "Python 是一种高级编程语言。"},
  {"role": "user", "content": "它适合做 AI 开发吗？"}
]
```

## 五、常见请求参数

| 参数 | 作用 | 说明 |
|---|---|---|
| `model` | 指定模型 | 必需 |
| `messages` | 对话消息 | 必需 |
| `temperature` | 控制采样随机性 | 越高通常越多样 |
| `top_p` | 核采样参数 | 控制候选 Token 范围 |
| `max_tokens` | 限制生成长度 | 部分服务使用其他字段名 |
| `stream` | 是否流式输出 | `true` / `false` |
| `stop` | 停止生成标记 | 取决于服务商支持情况 |

### temperature

较低的 temperature 通常让输出更集中、稳定；较高时输出通常更多样，但不代表更准确。不同模型对参数的支持和行为可能不同。

### top_p

Top-p 是核采样参数，与 temperature 都会影响采样过程。初学时不建议同时频繁调整两者，可先使用服务商默认值，再通过测试调整。

### max_tokens

限制生成内容的 Token 数量，不是字符数。部分模型或服务使用 `max_completion_tokens` 等字段名。

### stream

`stream: false` 通常等待生成完成后一次性返回；`stream: true` 则逐步返回生成内容。后续会在 Python 后端中实践流式输出。

## 六、Python 基础补充

### 1. 变量与字典

TypeScript：

```typescript
const model = 'gpt-4.1-mini'
const user = { name: 'Tom', age: 25 }
```

Python：

```python
model = "gpt-4.1-mini"
user = {"name": "Tom", "age": 25}
```

| TypeScript / JavaScript | Python |
|---|---|
| `const` / `let` | 直接赋值 |
| 对象 `{ key: value }` | 字典 `{"key": value}` |
| `null` | `None` |
| `true` / `false` | `True` / `False` |
| `console.log()` | `print()` |

### 2. 列表

```python
messages = [
    {"role": "system", "content": "你是助手"},
    {"role": "user", "content": "你好"},
]
```

Python 的 `list` 类似 JavaScript 数组，`dict` 类似 JavaScript 对象的键值结构。

### 3. 函数

```python
def add(a: int, b: int) -> int:
    return a + b
```

- `def` 定义函数。
- `:` 表示代码块开始。
- 缩进表示代码块范围，通常使用 4 个空格。
- `-> int` 是返回值类型注解。

### 4. 类型注解

```python
def greet(name: str) -> str:
    return f"你好，{name}"
```

Python 类型注解通常不会自动在运行时执行类型校验；后续可使用 Pydantic 实现数据校验。

## 七、实战一：使用 HTTPX 调用模型

### 1. 创建项目和虚拟环境

```text
ai-learning/
└── lesson-12/
    ├── main.py
    └── .env
```

创建并激活虚拟环境：

```bash
python -m venv .venv
```

Windows PowerShell：

```powershell
.venv\Scripts\activate
```

安装依赖：

```bash
pip install httpx python-dotenv
```

- `pip` 是 Python 包管理工具，类似 npm / pnpm。
- `venv` 用于隔离不同项目的依赖。

### 2. 配置环境变量

`.env`：

```env
LLM_API_KEY=你的真实API_KEY
LLM_BASE_URL=https://api.example.com/v1
LLM_MODEL=your-model-name
```

URL 和模型名称是占位示例，必须替换成实际服务商提供的配置。

### 3. 编写调用代码

`main.py`：

```python
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL")
MODEL = os.getenv("LLM_MODEL")


def chat():
    if not API_KEY or not BASE_URL or not MODEL:
        raise ValueError("缺少必要的模型 API 配置")

    url = f"{BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "你是一个专业的 Python 助手"},
            {"role": "user", "content": "请用简单的语言介绍 Python"},
        ],
        "temperature": 0.7,
        "stream": False,
    }

    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        print("模型回答：")
        print(content)


if __name__ == "__main__":
    chat()
```

运行：

```bash
python main.py
```

### 4. 关键代码解释

发送请求：

```python
response = client.post(url, headers=headers, json=payload)
```

与 JavaScript `fetch()` 类似。`json=payload` 会将 Python 数据结构编码为 JSON 请求体。

检查 HTTP 状态：

```python
response.raise_for_status()
```

如果响应状态码表示 HTTP 错误，会抛出异常。

解析 JSON：

```python
result = response.json()
content = result["choices"][0]["message"]["content"]
```

## 八、理解 API 响应结构

典型 Chat Completions 响应示例：

```json
{
  "id": "chatcmpl-example",
  "object": "chat.completion",
  "model": "your-model-name",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Python 是一种高级编程语言。"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 20,
    "completion_tokens": 15,
    "total_tokens": 35
  }
}
```

| 字段 | 说明 |
|---|---|
| `id` | 本次请求标识 |
| `model` | 实际返回的模型名称 |
| `choices` | 候选结果数组 |
| `message.content` | 模型回答内容 |
| `finish_reason` | 生成结束原因 |
| `prompt_tokens` | 输入 Token 数量 |
| `completion_tokens` | 输出 Token 数量 |
| `total_tokens` | 总 Token 数量 |

`usage` 可用于统计成本、监控模型消耗、分析 Prompt 长度和调用效率。不同服务可能不返回完全相同的字段。

## 九、实战二：使用 OpenAI Python SDK

### 1. 安装

```bash
pip install openai
```

### 2. 发起调用

```python
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)

response = client.chat.completions.create(
    model=os.getenv("LLM_MODEL"),
    messages=[
        {"role": "system", "content": "你是一个专业的 Python 助手"},
        {"role": "user", "content": "什么是 FastAPI？"},
    ],
    temperature=0.7,
)

print(response.choices[0].message.content)
```

### 3. 获取 Token 用量

```python
if response.usage:
    print("输入 Token：", response.usage.prompt_tokens)
    print("输出 Token：", response.usage.completion_tokens)
    print("总 Token：", response.usage.total_tokens)
```

### 4. HTTPX 与 SDK 的选择

| 对比 | HTTPX | OpenAI SDK |
|---|---|---|
| 抽象层级 | 较低 | 较高 |
| HTTP 细节 | 自己处理 | SDK 封装 |
| 响应结构 | JSON 字典 | SDK 对象 |
| 类型提示 | 需自行定义 | 提供类型支持 |
| 灵活性 | 较高 | 取决于 SDK 支持 |
| 适用场景 | 理解原理、特殊接口 | 常规模型调用 |

学习策略：先理解 HTTPX 的底层调用，再使用 SDK 进行正式业务开发。

## 十、实战三：封装可复用的 LLMClient

### 1. 项目结构

```text
lesson-12/
├── .env
├── .gitignore
├── requirements.txt
└── app/
    ├── __init__.py
    ├── config.py
    ├── llm_client.py
    └── main.py
```

一个 `.py` 文件就是一个模块；包含 `__init__.py` 的目录通常可以作为 Python 包。

### 2. 配置模块

`app/config.py`：

```python
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL")
MODEL = os.getenv("LLM_MODEL")
```

### 3. LLMClient

`app/llm_client.py`：

```python
from openai import OpenAI
from app.config import API_KEY, BASE_URL, MODEL


class LLMClient:
    def __init__(self):
        if not API_KEY or not BASE_URL or not MODEL:
            raise ValueError("缺少必要的模型 API 配置")

        self.client = OpenAI(
            api_key=API_KEY,
            base_url=BASE_URL,
            timeout=30.0,
            max_retries=2,
        )
        self.model = MODEL

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
    ) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )

        content = response.choices[0].message.content
        return content or ""
```

关键语法：

- `class` 定义类。
- `__init__` 是初始化方法，创建对象时执行。
- `self` 表示当前对象，类似 TypeScript 的 `this`。
- `list[dict[str, str]]` 是类型注解，表示字典列表。
- `-> str` 表示函数预期返回字符串。

### 4. 业务入口

`app/main.py`：

```python
from app.llm_client import LLMClient


def main():
    llm = LLMClient()
    messages = [
        {"role": "system", "content": "你是一个专业的 Python 助手"},
        {"role": "user", "content": "请解释一下 Python 中的 class"},
    ]
    answer = llm.chat(messages)
    print(answer)


if __name__ == "__main__":
    main()
```

运行：

```bash
python -m app.main
```

业务模块只需要使用统一接口：

```python
llm = LLMClient()
answer = llm.chat(messages)
```

将调用逻辑集中在 `LLMClient`，可以降低业务代码与具体模型服务之间的耦合。

## 十一、API 异常处理

常见 HTTP 状态码：

| 状态码 | 含义 | 常见原因 |
|---|---|---|
| 400 | Bad Request | 参数或请求格式错误 |
| 401 | Unauthorized | API Key 无效 |
| 403 | Forbidden | 没有访问权限 |
| 404 | Not Found | 接口路径或模型名称错误 |
| 429 | Too Many Requests | 调用频率或额度限制 |
| 500 | Internal Server Error | 服务端内部错误 |
| 502 / 503 / 504 | 网关或服务不可用 | 服务异常、超时等 |

OpenAI SDK 常见异常类型：

```python
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    RateLimitError,
)
```

给 `chat` 方法增加异常处理：

```python
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    RateLimitError,
)


def chat(
    self,
    messages: list[dict[str, str]],
    temperature: float = 0.7,
) -> str:
    try:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )
        content = response.choices[0].message.content
        return content or ""

    except RateLimitError as error:
        raise RuntimeError("模型调用频率超限，请稍后重试") from error
    except APITimeoutError as error:
        raise RuntimeError("模型请求超时") from error
    except APIConnectionError as error:
        raise RuntimeError("无法连接模型服务") from error
    except APIStatusError as error:
        raise RuntimeError(
            f"模型服务返回错误，HTTP 状态码：{error.status_code}"
        ) from error
```

工程原则：不要把所有异常都简单地当作模型调用失败并无限重试。

- 401：检查 API Key，不应盲目重试。
- 400：检查请求参数，不应盲目重试。
- 429：根据服务商限流策略等待后重试。
- 5xx：可以考虑有限次数的退避重试。
- 网络超时：结合请求是否可能已被服务端处理来判断。

## 十二、前后端职责分离

完整业务架构：

```text
Vue 前端
   |
   | POST /api/chat
   v
Python + FastAPI
   |
   | 调用 LLMClient
   v
大模型 API
```

不建议 Vue 直接调用模型 API，因为 API Key 会暴露在浏览器中，也难以统一实现鉴权、权限控制、Token 统计、限流和内容安全检查。

前端负责交互，Python 后端负责业务处理和模型调用。本课先完成客户端封装，后续再逐步引入 FastAPI。

## 十三、本课总结

| 知识点 | 需要掌握的内容 |
|---|---|
| API | 通过 HTTP 请求访问模型服务 |
| API Key | 模型服务认证凭证 |
| Base URL | 服务基础地址 |
| Model | 指定调用的模型 |
| Endpoint | 具体接口路径 |
| Messages | 模型对话上下文 |
| Role | system、user、assistant |
| Temperature | 控制采样随机性 |
| HTTPX | Python HTTP 请求库 |
| OpenAI SDK | 大模型 Python SDK |
| LLMClient | 统一封装模型调用 |
| 异常处理 | 识别认证、参数、限流和服务错误 |

最重要的三个认识：

1. 大模型 API 本质上是通过 HTTP 访问模型服务。
2. SDK 是对底层 API 调用的封装，理解 HTTP 请求有助于定位问题。
3. 业务系统应该通过 Python 后端调用模型，而不是把 API Key 暴露给前端。

## 十四、课后练习

### 练习一：独立完成一次 API 调用

使用 HTTPX 调用兼容 Chat Completions 的模型服务，打印模型回答。

### 练习二：使用 SDK 获取 Token 用量

使用 OpenAI Python SDK 调用模型，并打印 `prompt_tokens`、`completion_tokens`、`total_tokens`。

### 练习三：扩展 LLMClient

给 `chat` 方法增加 `model`、`temperature` 参数，并为 API 调用增加异常处理。

## 十五、下一课预告

**第十三课：Prompt Engineering（提示词工程）**

下一课将学习：

- System Prompt 和 User Prompt 如何设计。
- Zero-shot 和 Few-shot。
- 角色、任务、约束和输出格式。
- 可复用提示词模板。
- 使用 Python 管理 Prompt。

同时继续补充 Python 字符串处理、函数参数和模块组织知识。
