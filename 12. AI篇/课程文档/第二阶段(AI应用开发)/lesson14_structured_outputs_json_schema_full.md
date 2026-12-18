# 第十四课：结构化输出与 JSON Schema（Structured Outputs）

> 学习阶段：第二阶段——AI 应用开发  
> 技术栈：Python 3.11+、HTTPX、Pydantic 2.x、OpenAI-compatible Chat Completions API  
> 前置课程：第十二课《大模型 API 调用与 Python SDK 封装》、第十三课《Prompt Engineering》

---

## 一、本课定位：让模型输出成为可靠的数据

前两课解决了两个问题：

- 第十二课：Python 程序如何调用大模型。
- 第十三课：如何通过 Prompt 告诉模型应该完成什么任务。

本课解决第三个问题：**模型返回的内容，能否被程序稳定地解析、验证并用于业务逻辑？**

例如，开发一个 AI 代码审查功能。用户提交代码后，模型需要返回风险等级、问题列表、问题严重程度和修改建议。自然语言回答适合人阅读，但不适合程序稳定地提取字段。

本课完成后，你应当能够：

1. 区分普通文本、JSON Mode 和 Structured Outputs。
2. 阅读和编写常见 JSON Schema。
3. 使用 Pydantic 2 定义字段、嵌套对象、数组、枚举和约束。
4. 将 Pydantic 模型转换为 JSON Schema。
5. 在支持的 API 中请求结构化输出。
6. 在 Python 端处理 JSON 解析、Pydantic 验证和 API 响应异常。
7. 区分结构校验、语义校验和业务规则校验。
8. 将结构化输出接入 AI 应用的后端数据流。

本课不要求你记住所有 JSON Schema 关键字。重点是掌握最常用的结构，并能独立定义、验证和调试业务数据。

## 二、为什么不能直接使用自然语言回答？

假设模型返回：

```text
这段代码有两个问题：没有处理请求异常，变量命名也不够清晰。整体风险为 medium。
```

人可以理解，但程序很难稳定判断：

- 问题到底有几个？
- 每个问题的标题和建议是什么？
- 严重程度是否只能是 low、medium、high？
- 整体风险等级是什么？

如果让程序通过正则表达式或字符串截取提取信息，模型稍微改变措辞就可能导致解析失败。

更适合程序消费的结果是：

```json
{
  "risk_level": "medium",
  "issues": [
    {
      "title": "缺少异常处理",
      "severity": "high",
      "suggestion": "为请求过程增加异常处理"
    },
    {
      "title": "变量命名不清晰",
      "severity": "low",
      "suggestion": "使用更具描述性的变量名称"
    }
  ],
  "summary": "代码存在两个需要改进的问题"
}
```

这让后端可以直接读取 `risk_level`、遍历 `issues`，并把结果转换成 API 响应。

**核心原则：Prompt 解决任务表达，结构化输出解决数据形状，运行时验证解决输入可信度。**

## 三、JSON 基础：先分清 JSON 与 Python 对象

JSON 是一种语言无关的数据交换格式。常见类型如下：

| JSON 类型 | 示例 | Python 对应类型 |
|---|---|---|
| string | `"Tom"` | `str` |
| number | `25`、`3.14` | `int`、`float` |
| boolean | `true`、`false` | `bool` |
| null | `null` | `None` |
| array | `["Vue", "Python"]` | `list` |
| object | `{"name": "Tom"}` | `dict` |

JSON 语法注意事项：

1. 字符串和属性名使用双引号。
2. 对象或数组最后一个元素后不能有多余逗号。
3. JSON 不支持注释。
4. 布尔值写 `true` / `false`，不是 Python 的 `True` / `False`。
5. 空值写 `null`，不是 Python 的 `None`。

### 3.1 Python 的 JSON 编解码

```python
import json

json_text = '{"name": "Tom", "age": 25, "active": true}'
data = json.loads(json_text)

print(data["name"])  # Tom
print(type(data))    # <class 'dict'>

json_text_again = json.dumps(data, ensure_ascii=False)
print(json_text_again)
```

- `json.loads()`：JSON 字符串 → Python 对象。
- `json.dumps()`：Python 对象 → JSON 字符串。
- `ensure_ascii=False`：序列化中文时保留中文字符，便于阅读。

注意：`json.loads()` 只验证 JSON 语法，不会验证业务字段。

下面的 JSON 是合法的：

```json
{"name": 123, "age": "二十五岁"}
```

但如果业务要求 `name` 是字符串、`age` 是整数，它就不符合业务数据结构。

所以我们需要 JSON Schema 和 Pydantic。

## 四、JSON Mode 与 Structured Outputs

这两个概念相关，但不是同一件事。

### 4.1 普通文本输出

默认情况下，模型可以返回自然语言、Markdown、代码块或混合内容。即使 Prompt 写着“只返回 JSON”，这也只是指令，不等于 API 层面的格式保证。

### 4.2 JSON Mode

JSON Mode 的目标是让模型输出合法 JSON。它主要约束输出格式，不负责完整定义业务字段。

例如下面的数据是合法 JSON：

```json
{
  "name": "Tom",
  "age": "二十五岁"
}
```

但如果要求 `age` 必须是整数，这个结果仍然不符合业务结构。

### 4.3 Structured Outputs

Structured Outputs 更进一步：在服务商、模型和接口支持的前提下，调用方可以提供 JSON Schema，让模型按指定结构生成结果。

例如约束：

- 根节点必须是对象。
- 必须有 `name` 和 `age`。
- `name` 必须是字符串。
- `age` 必须是整数。
- 不允许额外属性。

### 4.4 三种方式的区别

| 方式 | 主要目标 | 是否描述字段结构 | 本地是否仍需验证 |
|---|---|---|---|
| 普通文本 + Prompt | 用自然语言指导模型 | 否 | 是 |
| JSON Mode | 尽量保证合法 JSON | 通常不保证完整业务结构 | 是 |
| Structured Outputs | 按 Schema 约束输出结构 | 是，受服务商支持范围限制 | 是 |

必须记住：**OpenAI-compatible 不代表所有服务商都完整支持相同的结构化输出能力。** 不同平台对 `response_format`、JSON Schema 子集、严格模式、模型支持范围和错误响应的定义可能不同。集成前要查目标服务商当前文档，不能只因为接口路径相似就假设参数完全兼容。

此外，结构化输出不能消除拒绝响应、截断、超时、限流和服务端错误等情况。

## 五、JSON Schema：用规则描述 JSON 数据

JSON Schema 是描述 JSON 数据结构和约束的规范。可以把它理解为数据的“结构说明书”。

### 5.1 一个简单 Schema

```json
{
  "type": "object",
  "properties": {
    "name": {"type": "string"},
    "age": {"type": "integer"}
  },
  "required": ["name", "age"],
  "additionalProperties": false
}
```

关键字段：

| 关键字 | 作用 |
|---|---|
| `type` | 指定数据类型，例如 object、string、integer、number、boolean、array、null |
| `properties` | 定义对象的属性 |
| `required` | 指定必须出现的属性名 |
| `additionalProperties` | 控制是否允许未声明的属性 |
| `enum` | 限制字段只能取给定值之一 |
| `items` | 定义数组元素的结构 |
| `minimum` / `maximum` | 数值范围 |
| `minLength` / `maxLength` | 字符串长度范围 |
| `description` | 对字段含义进行说明 |

### 5.2 required 与 nullable 不是一回事

这是非常容易混淆的地方。

- `required` 控制字段是否必须出现。
- `type` 是否包含 `null`，控制字段值是否可以为空。

例如：

```json
{
  "type": "object",
  "properties": {
    "nickname": {
      "type": ["string", "null"]
    }
  },
  "required": ["nickname"],
  "additionalProperties": false
}
```

这里 `nickname` 必须出现，但它的值可以是字符串或 `null`。

如果 `nickname` 不在 `required` 数组里，则它可以缺失。

### 5.3 枚举约束

```json
{
  "type": "string",
  "enum": ["low", "medium", "high"]
}
```

只能接受三个值之一。`urgent` 不符合约束。

### 5.4 数组与嵌套对象

```json
{
  "type": "object",
  "properties": {
    "issues": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "title": {"type": "string"},
          "severity": {
            "type": "string",
            "enum": ["low", "medium", "high"]
          }
        },
        "required": ["title", "severity"],
        "additionalProperties": false
      }
    }
  },
  "required": ["issues"],
  "additionalProperties": false
}
```

`issues` 是数组，`items` 定义数组中每个元素的结构。

### 5.5 JSON Schema 与 TypeScript 类型的关系

TypeScript：

```typescript
interface ReviewIssue {
  title: string
  severity: 'low' | 'medium' | 'high'
}

interface ReviewResult {
  issues: ReviewIssue[]
}
```

JSON Schema 是跨语言的数据结构描述规范；TypeScript Interface 是 TypeScript 编译期类型系统的一部分。两者表达的数据结构可以相似，但职责和执行时机不同。

## 六、Pydantic：Python 运行时数据验证

### 6.1 安装与版本

本课使用 Pydantic 2.x：

```bash
pip install "pydantic>=2,<3"
```

### 6.2 BaseModel：定义数据模型

```python
from pydantic import BaseModel


class User(BaseModel):
    name: str
    age: int
    is_active: bool


user = User(name="Tom", age=25, is_active=True)
print(user.name)
print(user.age)
```

Pydantic 模型不仅描述字段，还能在运行时解析和验证传入数据。

### 6.3 Pydantic 与 TypeScript Interface

```typescript
interface User {
  name: string
  age: number
}

const user = await response.json() as User
```

`as User` 只是类型断言，不会在运行时检查服务端数据。若要在 TypeScript 运行时验证，通常需要 Zod 等校验库。

Pydantic 则可以在 Python 运行时验证数据：

```python
user = User.model_validate({"name": "Tom", "age": "wrong"})
```

上面的调用会抛出 `ValidationError`。

### 6.4 Field：增加字段约束

```python
from pydantic import BaseModel, Field


class User(BaseModel):
    name: str = Field(min_length=1, max_length=30, description="用户姓名")
    age: int = Field(ge=0, le=120, description="用户年龄")
```

常见约束：

- `min_length` / `max_length`：字符串或集合长度范围。
- `ge`：大于等于。
- `gt`：大于。
- `le`：小于等于。
- `lt`：小于。
- `description`：字段说明，可用于生成 Schema 和辅助模型理解字段含义。

### 6.5 必填、可选与 null

Pydantic 2 中需要明确区分：

```python
class Profile(BaseModel):
    name: str                  # 必填，不允许 None
    nickname: str | None      # 必填，但允许 None
    email: str | None = None  # 非必填，缺省为 None
```

关键点：`str | None` 只表示值可以是字符串或 None，不代表字段可以缺失。要让字段可缺省，需要提供默认值，例如 `= None`。

### 6.6 Literal 与 Enum

使用 Literal 限定固定值：

```python
from typing import Literal
from pydantic import BaseModel


class ReviewMeta(BaseModel):
    risk_level: Literal["low", "medium", "high"]
```

也可以使用 Enum：

```python
from enum import Enum
from pydantic import BaseModel


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Issue(BaseModel):
    severity: Severity
```

Literal 适合简单固定值；Enum 适合多个模型或业务模块需要复用的枚举定义。

### 6.7 数组与嵌套模型

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, description="问题标题")
    severity: Literal["low", "medium", "high"]
    suggestion: str = Field(min_length=1, description="修改建议")


class ReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_level: Literal["low", "medium", "high"]
    issues: list[ReviewIssue]
    summary: str
```

`list[ReviewIssue]` 表示列表中的每个元素都必须能被解析为 `ReviewIssue`。

### 6.8 extra：如何处理额外字段

Pydantic 默认配置通常会忽略未声明字段。对于模型输出，常见做法是明确禁止额外字段：

```python
from pydantic import BaseModel, ConfigDict


class StrictOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    result: str
```

`extra` 常见选项：

- `"ignore"`：忽略额外字段（默认行为）。
- `"forbid"`：出现额外字段时报错。
- `"allow"`：保留额外字段。

是否禁止额外字段应由业务决定。需要稳定 API 契约时，`forbid` 通常更容易发现模型输出偏差。

### 6.9 严格模式 strict

Pydantic 默认可能进行类型转换。例如某些场景下，字符串 `"25"` 可以被解析为整数 `25`。这称为宽松（lax）校验。

如果希望输入类型必须严格匹配，可以使用严格模式：

```python
from pydantic import BaseModel, ConfigDict


class StrictUser(BaseModel):
    model_config = ConfigDict(strict=True)

    name: str
    age: int
```

此时 `age="25"` 不会被当作整数接受。

严格模式不是所有场景都必须开启。应根据数据来源和 API 契约决定。对模型输出做严格验证可以减少隐式转换，但也可能拒绝某些本来可以安全转换的数据。

### 6.10 生成 JSON Schema

```python
schema = ReviewResult.model_json_schema()
print(schema)
```

Pydantic 可以从模型定义生成 JSON Schema。这样可以让数据模型成为主要维护来源，减少 Python 校验模型与 Schema 手工定义不一致的风险。

需要注意：Pydantic 生成的 Schema 不保证能直接用于每一家模型服务商的 Structured Outputs。生成结果可能包含 `$defs`、`$ref`、格式约束或其他 Schema 关键字，而不同服务商支持的 JSON Schema 子集可能不同。不要未经检查就假设完全兼容。

### 6.11 常用解析和序列化方法

```python
# Python dict -> Pydantic 对象
result = ReviewResult.model_validate(data)

# JSON 字符串 -> Pydantic 对象
result = ReviewResult.model_validate_json(json_text)

# Pydantic 对象 -> Python dict
data = result.model_dump()

# Pydantic 对象 -> JSON 字符串
json_text = result.model_dump_json()
```

区别：

- `model_validate()` 接收 Python 对象，常见是 dict。
- `model_validate_json()` 接收 JSON 字符串或字节。
- `model_dump()` 返回 Python 对象。
- `model_dump_json()` 返回 JSON 字符串。

如果 API 响应内容已经是 JSON 字符串，可以直接使用 `model_validate_json(content)`，省去显式 `json.loads()`。但如果需要区分 JSON 解析错误与字段验证错误，就可以分两步处理。

## 七、构建可复用的结构化输出模型

下面以代码审查为例，完整定义输出结构。

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, description="问题标题")
    severity: Literal["low", "medium", "high"] = Field(
        description="问题严重程度"
    )
    suggestion: str = Field(min_length=1, description="修改建议")


class ReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_level: Literal["low", "medium", "high"]
    issues: list[ReviewIssue]
    summary: str = Field(min_length=1)
```

验证一份数据：

```python
raw_data = {
    "risk_level": "medium",
    "issues": [
        {
            "title": "缺少异常处理",
            "severity": "high",
            "suggestion": "为网络请求增加异常处理",
        }
    ],
    "summary": "发现一个需要优先处理的问题",
}

result = ReviewResult.model_validate(raw_data)
print(result.risk_level)
print(result.issues[0].title)
```

错误示例：

```python
bad_data = {
    "risk_level": "critical",
    "issues": [],
    "summary": "风险等级不合法",
    "unexpected": "额外字段",
}

result = ReviewResult.model_validate(bad_data)
```

这会触发 `ValidationError`，因为枚举值不合法且出现了额外字段。

## 八、把结构化输出接入大模型 API

本节展示通用的 OpenAI-compatible Chat Completions 形式。请把它理解为接口集成模式示例，而不是所有平台都保证支持的统一标准。实际使用时，需要核对服务商文档中的 Base URL、模型名称、`response_format` 格式和严格模式支持情况。

### 8.1 环境变量

`.env`：

```env
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://your-provider.example/v1
LLM_MODEL=your-model-name
```

安装依赖：

```bash
pip install httpx pydantic python-dotenv
```

读取环境变量：

```python
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("LLM_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL")
MODEL = os.getenv("LLM_MODEL")

if not API_KEY or not BASE_URL or not MODEL:
    raise RuntimeError("缺少 LLM_API_KEY、LLM_BASE_URL 或 LLM_MODEL 配置")
```

API Key 只能放在服务端环境变量或密钥管理系统中，不能写进 Vue 前端代码、提交到 Git 或返回给浏览器。

### 8.2 Prompt 模板

~~~python
def build_code_review_prompt(code: str) -> str:
    return f"""
请审查下面的代码，关注逻辑错误、异常处理、安全风险和可维护性。
如果没有发现问题，issues 返回空数组。
只根据代码中能观察到的事实进行判断，不要编造不存在的问题。

待审查代码：
```python
{code}
``` 
"""
~~~

Prompt 提供任务背景和判断标准；Schema 定义结果的数据形状。两者互补，不要用 Prompt 代替 Schema。

### 8.3 JSON Mode 请求示例

某些 OpenAI-compatible 服务商支持类似下面的 JSON Mode 参数：

```python
payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": "你是代码审查助手。请只返回 JSON。"},
        {"role": "user", "content": build_code_review_prompt(code)},
    ],
    "response_format": {"type": "json_object"},
    "temperature": 0,
    "stream": False,
}
```

这通常只要求 JSON 对象格式。它不等于已经约束了 `ReviewResult` 的字段、类型和枚举值。仍然要用 Pydantic 验证。

### 8.4 Structured Outputs 请求示例

常见的 JSON Schema 请求形态如下：

```python
schema = ReviewResult.model_json_schema()

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": "你是代码审查助手。"},
        {"role": "user", "content": build_code_review_prompt(code)},
    ],
    "response_format": {
        "type": "json_schema",
        "json_schema": {
            "name": "review_result",
            "strict": True,
            "schema": schema,
        },
    },
    "temperature": 0,
    "stream": False,
}
```

重要提醒：上面是常见请求形态示意。某些服务商可能不支持 `json_schema`，可能不支持 `strict`，也可能只支持 JSON Schema 的部分关键字。Pydantic 生成的 Schema 也可能需要按服务商支持的子集调整。遇到 400 错误时，先检查服务商文档和实际请求体，不要直接判断为模型输出错误。

### 8.5 HTTPX 请求与响应检查

下面把网络调用和数据解析分开，便于测试与维护：

```python
import httpx


def request_chat_completion(
    *,
    api_key: str,
    base_url: str,
    payload: dict,
) -> dict:
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException as exc:
        raise RuntimeError("调用模型 API 超时") from exc
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        # 生产环境应记录经过脱敏的错误信息，不要记录 API Key。
        raise RuntimeError(f"模型 API 返回 HTTP {status_code}") from exc
    except httpx.RequestError as exc:
        raise RuntimeError("模型 API 网络请求失败") from exc
```

这里区分：

- `TimeoutException`：请求超时。
- `HTTPStatusError`：服务端返回非成功 HTTP 状态码。
- `RequestError`：连接、DNS 等请求层错误。

真实项目还应根据状态码区分鉴权失败、参数错误、限流和服务端故障，并采用有限重试与退避策略。

### 8.6 解析 Chat Completions 响应

常见 Chat Completions 响应中，模型内容位于：

```python
content = response_data["choices"][0]["message"]["content"]
```

但生产代码不要直接假设所有字段一定存在。需要处理空 choices、空 content、拒绝响应以及截断情况。不同服务商响应结构也可能不同。

```python
def extract_message_content(response_data: dict) -> str:
    choices = response_data.get("choices") or []
    if not choices:
        raise ValueError("模型响应中没有 choices")

    choice = choices[0]
    message = choice.get("message") or {}

    # 某些服务商会使用 refusal 字段或其他拒绝标识。
    if message.get("refusal"):
        raise ValueError("模型拒绝处理该请求")

    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("模型返回内容为空或格式不符合预期")

    finish_reason = choice.get("finish_reason")
    if finish_reason == "length":
        raise ValueError("模型输出可能因长度限制而被截断")

    return content
```

拒绝标识和 `finish_reason` 的具体字段可能因服务商而异，需要以目标平台响应文档为准。

### 8.7 Pydantic 验证响应

方式一：分两步，便于区分 JSON 语法错误和结构错误。

```python
import json
from pydantic import ValidationError


def parse_review_result(content: str) -> ReviewResult:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("模型返回的内容不是合法 JSON") from exc

    try:
        return ReviewResult.model_validate(data)
    except ValidationError as exc:
        raise ValueError("模型返回的数据不符合 ReviewResult 结构") from exc
```

方式二：直接使用 Pydantic 解析 JSON 字符串。

```python
result = ReviewResult.model_validate_json(content)
```

第二种写法更简洁；第一种更适合需要把 JSON 解析失败和字段验证失败分别记录的场景。

### 8.8 组合成完整调用函数

```python
import json
import httpx
from pydantic import ValidationError


def review_code(
    code: str,
    api_key: str,
    base_url: str,
    model: str,
) -> ReviewResult:
    schema = ReviewResult.model_json_schema()

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是专业的代码审查助手。"},
            {"role": "user", "content": build_code_review_prompt(code)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "review_result",
                "strict": True,
                "schema": schema,
            },
        },
        "temperature": 0,
        "stream": False,
    }

    response_data = request_chat_completion(
        api_key=api_key,
        base_url=base_url,
        payload=payload,
    )
    content = extract_message_content(response_data)

    try:
        raw_data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("模型响应不是合法 JSON") from exc

    try:
        result = ReviewResult.model_validate(raw_data)
    except ValidationError as exc:
        raise ValueError("模型响应未通过数据结构校验") from exc

    validate_review_business_rules(result)
    return result
```

注意：这个函数假设目标服务商支持示例中的 JSON Schema 请求形式。若不支持，应替换为该平台支持的 JSON Mode 或其他结构化输出能力，但本地验证步骤仍应保留。

## 九、结构校验、语义校验与业务规则校验

这是工程实践中非常重要的区别。

### 9.1 结构校验

检查数据形状是否正确：

- 字段是否存在。
- 类型是否正确。
- 枚举值是否允许。
- 是否存在不允许的额外字段。

这主要由 Pydantic 完成。

### 9.2 语义校验

数据结构正确，不代表内容有意义。例如：

```json
{
  "title": "",
  "severity": "high",
  "suggestion": "没有问题"
}
```

如果只定义 `title: str`，空字符串仍然是字符串。可以通过 `Field(min_length=1)` 等约束解决部分问题，但更复杂的语义仍需要额外逻辑或人工审核。

### 9.3 业务规则校验

例如模型返回：

```json
{
  "risk_level": "low",
  "issues": [
    {
      "title": "存在 SQL 注入风险",
      "severity": "high",
      "suggestion": "使用参数化查询"
    }
  ],
  "summary": "代码没有明显问题"
}
```

结构合法，但整体风险等级与最高问题严重程度矛盾。

可以增加业务规则：

```python
SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3}


def validate_review_business_rules(result: ReviewResult) -> None:
    highest_issue_level = max(
        (SEVERITY_ORDER[item.severity] for item in result.issues),
        default=0,
    )
    overall_level = SEVERITY_ORDER[result.risk_level]

    if overall_level < highest_issue_level:
        raise ValueError("整体风险等级不能低于最高问题等级")
```

结构校验回答“数据长得对不对”；业务校验回答“数据在业务上是否合理”。两者不能互相替代。

## 十、常见异常与处理策略

| 情况 | 可能原因 | 建议处理 |
|---|---|---|
| HTTP 400 | 参数错误、Schema 不受支持 | 检查请求体、模型和服务商支持范围，不要盲目重试 |
| HTTP 401/403 | Key 错误或权限不足 | 检查密钥和账户权限 |
| HTTP 404 | Base URL、路径或模型名错误 | 核对服务商文档 |
| HTTP 429 | 限流或额度限制 | 按服务商规则退避重试，限制重试次数 |
| HTTP 5xx | 服务端异常 | 可有限重试，并记录请求追踪信息 |
| Timeout | 请求超时 | 设置合理超时；视任务特点决定是否重试 |
| JSONDecodeError | 返回内容不是合法 JSON | 检查是否为拒绝、截断、代码围栏或服务商非预期格式 |
| ValidationError | JSON 合法但字段不符合模型 | 记录错误路径；判断是否可修复或需要重新请求 |
| 业务校验失败 | 字段组合不符合业务规则 | 进入修正、人工审核或明确失败流程 |

不要把所有异常都当成“模型 JSON 格式错误”。网络、鉴权、限流、Schema 不兼容和数据验证是不同层次的问题。

### 10.1 是否应该自动重试？

建议遵循：

1. 参数错误、鉴权失败、Schema 不兼容：修复配置，不要重复请求。
2. 限流：按服务商要求退避，并设置最大次数。
3. 暂时性网络或服务端错误：可以有限重试。
4. JSON 或字段校验失败：可以考虑把校验错误摘要交给模型进行一次修正，但必须限制次数。
5. 业务规则失败：不能简单无限重试；可能需要重新分析、人工审核或返回明确状态。

重试会增加延迟和费用。必须设置最大次数、超时和日志，不能无限循环。

## 十一、项目结构建议

可以把本课代码整理为：

```text
ai-app/
├── .env
├── .gitignore
├── requirements.txt
└── app/
    ├── main.py
    ├── config.py
    ├── llm_client.py
    ├── prompts.py
    ├── schemas.py
    └── services/
        └── code_review.py
```

职责划分：

| 文件 | 职责 |
|---|---|
| `config.py` | 读取和检查环境配置 |
| `llm_client.py` | 网络请求、鉴权、超时、基础 API 错误处理 |
| `prompts.py` | Prompt 模板 |
| `schemas.py` | Pydantic 数据模型 |
| `services/code_review.py` | 组织代码审查业务流程、结构解析和业务校验 |
| `main.py` | 应用入口；后续 FastAPI 课程再扩展为 HTTP 接口 |

边界原则：

- Prompt 文件不负责发送网络请求。
- Schema 文件不负责业务流程。
- LLM Client 不应包含具体业务判断。
- Service 层负责组合 Prompt、模型调用、数据校验和业务规则。

## 十二、测试：不调用真实模型也能验证数据层

结构化输出不应该只能通过真实 API 测试。大部分数据模型和业务规则都可以离线测试。

### 12.1 测试合法数据

```python
def test_valid_review_result():
    data = {
        "risk_level": "high",
        "issues": [
            {
                "title": "缺少异常处理",
                "severity": "high",
                "suggestion": "增加异常处理",
            }
        ],
        "summary": "发现高风险问题",
    }

    result = ReviewResult.model_validate(data)
    assert result.risk_level == "high"
    assert len(result.issues) == 1
```

### 12.2 测试非法枚举

```python
from pydantic import ValidationError


def test_invalid_risk_level():
    data = {
        "risk_level": "urgent",
        "issues": [],
        "summary": "测试",
    }

    try:
        ReviewResult.model_validate(data)
        assert False, "预期应当验证失败"
    except ValidationError:
        pass
```

实际项目中可以使用 pytest，将合法数据、缺字段、错误类型、非法枚举、额外字段、空字符串和业务矛盾分别覆盖。

## 十三、课后练习

### 练习一：定义用户反馈模型

定义 `FeedbackResult`，字段如下：

| 字段 | 类型 | 约束 |
|---|---|---|
| `category` | 字符串枚举 | `bug`、`feature`、`complaint` |
| `priority` | 字符串枚举 | `low`、`medium`、`high` |
| `summary` | 字符串 | 至少 1 个字符 |
| `keywords` | 字符串数组 | 可以为空数组 |

要求使用 Pydantic 2 定义模型，并禁止额外字段。

### 练习二：验证数据

合法数据：

```python
feedback = {
    "category": "bug",
    "priority": "high",
    "summary": "登录页面无法正常提交",
    "keywords": ["登录", "提交", "异常"],
}
```

完成：

1. 使用 `model_validate()` 解析。
2. 输出分类、优先级和关键词。
3. 将 `priority` 改成 `urgent`，观察错误。
4. 添加一个未定义字段，观察 `extra="forbid"` 的效果。
5. 使用 `model_json_schema()` 生成 Schema。

### 练习三：区分三类失败

分别构造并处理：

1. 不合法 JSON 字符串。
2. 合法 JSON，但缺少必填字段。
3. 合法 JSON，但字段类型或枚举值错误。
4. 结构合法，但业务规则不合理。

### 练习四：接入模型 API

把反馈分类模型接入之前的 `LLMClient` 调用流程：

```text
用户反馈
  ↓
Prompt 模板
  ↓
LLM API
  ↓
模型响应检查
  ↓
JSON 解析
  ↓
Pydantic 验证
  ↓
业务规则验证
  ↓
FeedbackResult
```

如果服务商支持 JSON Schema Structured Outputs，尝试使用 Schema 约束；如果只支持 JSON Mode，也要在本地进行 Pydantic 验证。

### 练习五：思考题

1. 为什么 JSON Mode 不能代替 Pydantic？
2. 为什么 `str | None` 和 `str | None = None` 不一样？
3. 为什么即使 Structured Outputs 成功，也要检查拒绝响应和截断？
4. 为什么 Schema 校验通过，业务规则仍可能失败？
5. 如果服务商不支持 Pydantic 生成的某个 Schema 关键字，你会如何处理？

## 十四、本课总结

本课建立了从模型输出到后端可靠数据的完整链路：

```text
Prompt：告诉模型要完成什么任务
        ↓
API 输出约束：JSON Mode / Structured Outputs
        ↓
响应检查：拒绝、空内容、截断、API 错误
        ↓
JSON 解析：确认内容是合法 JSON
        ↓
Pydantic：验证字段、类型、枚举和嵌套结构
        ↓
业务规则：检查字段组合是否符合业务逻辑
        ↓
业务服务：将可信数据交给后续程序使用
```

必须掌握的知识点：

| 知识点 | 核心认识 |
|---|---|
| JSON | 跨语言的数据交换格式 |
| JSON Schema | 描述 JSON 结构与约束的规范 |
| JSON Mode | 主要约束合法 JSON 格式 |
| Structured Outputs | 在服务商支持范围内按 Schema 约束输出 |
| Pydantic | Python 运行时数据解析和验证 |
| `model_validate()` | 验证 Python 对象并构建模型 |
| `model_validate_json()` | 从 JSON 字符串解析并验证 |
| `model_json_schema()` | 从 Pydantic 模型生成 JSON Schema |
| `model_dump()` | 模型对象转换为 Python 字典 |
| `ValidationError` | 数据未通过 Pydantic 验证 |
| 业务规则校验 | 检查结构正确之外的业务合理性 |

本课最重要的结论：**不要把模型输出直接当成可信业务数据。模型输出必须经过响应检查、解析、结构验证和业务规则验证，才能进入后续业务流程。**

## 十五、下一课预告

**第十五课：Function Calling / Tool Calling（函数调用与工具调用）**

下一课将学习如何让模型决定调用后端提供的工具，例如查询订单、查询天气或调用内部业务接口。我们会重点讲清楚：

- Function Calling 是什么，以及它和普通文本生成的区别。
- 如何定义工具名称、描述和参数 Schema。
- 模型如何返回工具调用请求。
- Python 后端如何校验参数并执行函数。
- 如何把工具执行结果返回给模型。
- 为什么工具权限、参数校验和执行结果都必须由后端控制。

这会让应用从“生成文本和结构化数据”迈向“通过工具与外部系统交互”。
