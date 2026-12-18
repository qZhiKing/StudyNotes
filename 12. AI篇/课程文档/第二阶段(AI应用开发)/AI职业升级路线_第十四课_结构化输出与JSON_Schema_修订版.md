# 第十四课：结构化输出与 JSON Schema（Structured Outputs）

## 本课目标

1. 理解普通文本输出、JSON Mode 和 Structured Outputs 的区别。
2. 掌握 JSON Schema 的常见字段。
3. 使用 Pydantic 定义 Python 数据模型。
4. 将模型返回的 JSON 解析、验证并转换为 Python 对象。
5. 区分 JSON 语法校验、数据结构校验和业务规则校验。
6. 将结构化输出接入此前的 HTTPX / LLMClient 调用流程。

## 一、为什么需要结构化输出

自然语言适合人与人交流，但程序很难稳定地从任意自然语言中提取字段。AI 应用通常需要模型返回固定结构，例如代码审查结果：

```json
{
  "risk_level": "medium",
  "issues": [
    {
      "title": "缺少异常处理",
      "severity": "high",
      "suggestion": "为接口请求增加异常捕获"
    }
  ],
  "summary": "代码存在需要改进的问题"
}
```

结构化输出的目标是让模型返回可被程序稳定消费的数据，而不只是看起来合理的文本。

## 二、JSON 基础

JSON 常见类型：`string`、`number`、`boolean`、`null`、`array`、`object`。

注意：JSON 字符串使用双引号；不支持注释和尾随逗号；布尔值为 `true` / `false`；空值为 `null`。

Python 内置 `json` 模块：

```python
import json

json_text = '{"name": "Tom", "age": 25, "is_active": true}'
data = json.loads(json_text)  # JSON 字符串 -> Python 对象
json_text_again = json.dumps(data, ensure_ascii=False)  # Python 对象 -> JSON 字符串
```

`json.loads()` 只负责 JSON 语法解析，不负责验证字段是否符合业务要求。合法 JSON 也可能包含错误类型或缺失字段。

## 三、JSON Mode 与 Structured Outputs

### JSON Mode

主要目标是让模型输出合法 JSON，但通常不保证字段齐全、字段类型正确、枚举值合法或没有额外字段。

### Structured Outputs

通过 JSON Schema 进一步约束模型输出的结构，例如字段、类型、必填项和额外字段限制。

| 对比 | JSON Mode | Structured Outputs |
|---|---|---|
| 输出 JSON 格式 | 目标是保证 | 目标是保证 |
| 字段和类型约束 | 不保证 | 按 Schema 约束 |
| 必填字段 | 不保证 | 可指定 |
| 额外字段 | 不保证 | 可限制 |

不同模型和服务商的支持范围、参数格式及 Schema 子集可能不同。OpenAI-compatible 不代表完整支持相同的 `response_format` 能力。必须按实际服务商文档适配。即使使用 Structured Outputs，也要在本地验证，并处理拒绝、截断、超时和服务端错误。

## 四、JSON Schema

示例：

```json
{
  "type": "object",
  "properties": {
    "risk_level": {
      "type": "string",
      "enum": ["low", "medium", "high"]
    },
    "summary": { "type": "string" }
  },
  "required": ["risk_level", "summary"],
  "additionalProperties": false
}
```

常见字段：

| 字段 | 作用 |
|---|---|
| `type` | 指定数据类型 |
| `properties` | 定义对象属性 |
| `required` | 指定必填属性 |
| `enum` | 限制允许值 |
| `items` | 定义数组元素结构 |
| `additionalProperties` | 是否允许额外属性 |
| `minimum` / `maximum` | 数值范围 |
| `minLength` / `maxLength` | 字符串长度范围 |

数组和嵌套对象通过 `type: array`、`items` 和嵌套的 `properties` 描述。

## 五、Pydantic：Python 运行时数据验证

安装：

```bash
pip install pydantic
```

建议使用 Pydantic 2.x。

### 基础模型

```python
from pydantic import BaseModel

class User(BaseModel):
    name: str
    age: int
    is_active: bool

user = User(name="Tom", age=25, is_active=True)
print(user.name)
```

不符合类型的数据会触发 `ValidationError`。

### 与 TypeScript 对比

```typescript
interface User {
  name: string
  age: number
  isActive: boolean
}
```

TypeScript Interface 主要提供编译期类型约束，不会自动验证运行时收到的 API 数据。Pydantic 会在 Python 程序运行时解析并验证实际数据。

### Field 字段约束

```python
from pydantic import BaseModel, Field

class User(BaseModel):
    name: str = Field(min_length=1, max_length=30, description="用户姓名")
    age: int = Field(ge=0, le=120, description="用户年龄")
```

### 可选字段

```python
class User(BaseModel):
    name: str
    email: str | None = None
```

`email: str | None` 表示允许字符串或 None，但没有默认值时仍然是必填字段；`= None` 才表示可以不传。

### Literal 枚举约束

```python
from typing import Literal
from pydantic import BaseModel

class ReviewResult(BaseModel):
    risk_level: Literal["low", "medium", "high"]
```

传入 `critical` 会校验失败。

### 嵌套模型和数组

```python
from typing import Literal
from pydantic import BaseModel, Field

class ReviewIssue(BaseModel):
    title: str = Field(description="问题标题")
    severity: Literal["low", "medium", "high"]
    suggestion: str = Field(description="修改建议")

class ReviewResult(BaseModel):
    risk_level: Literal["low", "medium", "high"]
    issues: list[ReviewIssue]
    summary: str
```

Pydantic 可以把符合结构的字典解析成嵌套模型对象。

### 生成 JSON Schema

```python
schema = ReviewResult.model_json_schema()
print(schema)
```

常用方法：

- `model_json_schema()`：生成 JSON Schema。
- `model_validate(data)`：验证数据并构建模型对象。
- `model_dump()`：转换成 Python 字典。
- `model_dump_json()`：转换成 JSON 字符串。

## 六、实战：AI 代码审查结构化输出

项目目录建议：

```text
ai-app/
├── .env
├── main.py
├── llm_client.py
├── prompts.py
├── schemas.py
└── requirements.txt
```

### 1. schemas.py

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(description="问题标题", min_length=1)
    severity: Literal["low", "medium", "high"]
    suggestion: str = Field(description="修改建议", min_length=1)

class ReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_level: Literal["low", "medium", "high"]
    issues: list[ReviewIssue]
    summary: str
```

`extra="forbid"` 表示拒绝未声明字段，效果类似 JSON Schema 的 `additionalProperties: false`。

### 2. prompts.py

~~~python
def build_code_review_prompt(code: str) -> str:
    return f"""
请审查下面的 Python 代码。
重点关注逻辑问题、异常处理、潜在安全问题和可维护性。
如果没有发现问题，issues 返回空数组。

待审查代码：
```python
{code}
```
"""
~~~

Prompt 提供任务和业务背景；Structured Outputs 约束数据结构，两者职责不同。

### 3. HTTPX 调用和本地验证

下面是常见的 OpenAI-compatible Chat Completions JSON Schema 请求形式。服务商可能不支持 `json_schema`、`strict` 或 Pydantic 生成 Schema 中的某些特性，使用前应核对服务商文档。

```python
import json
import httpx
from pydantic import ValidationError
from schemas import ReviewResult
from prompts import build_code_review_prompt


def review_code(code: str, api_key: str, base_url: str, model: str) -> ReviewResult:
    url = f"{base_url.rstrip('/')}/chat/completions"
    schema = ReviewResult.model_json_schema()

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是一个专业的 Python 代码审查助手。"},
            {"role": "user", "content": build_code_review_prompt(code)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "code_review_result",
                "strict": True,
                "schema": schema,
            },
        },
        "temperature": 0,
        "stream": False,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()

    content = result["choices"][0]["message"]["content"]

    try:
        data = json.loads(content)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError("模型返回的内容不是有效 JSON") from exc

    try:
        return ReviewResult.model_validate(data)
    except ValidationError as exc:
        raise ValueError("模型返回的数据不符合审查结果结构") from exc
```

生产代码还应检查响应是否为空、是否为拒绝响应、finish reason 是否表示截断，并针对不同服务商的响应格式做适配。不要假定所有 OpenAI-compatible 服务完全一致。

### 4. 调用和序列化

```python
result = review_code(
    code='''
def get_user():
    response = requests.get("https://example.com/user")
    return response.json()
''',
    api_key=API_KEY,
    base_url=BASE_URL,
    model=MODEL,
)

print(result.risk_level)
for issue in result.issues:
    print(issue.title, issue.severity, issue.suggestion)

response_data = result.model_dump()
response_json = result.model_dump_json()
```

## 七、工程实践

### 1. 分层处理错误

- `JSONDecodeError`：字符串不是合法 JSON。
- `ValidationError`：JSON 合法，但字段结构或类型不符合模型。
- 业务校验错误：结构正确，但字段之间的业务逻辑不合理。

### 2. 业务规则校验示例

```python
def validate_review_business_rules(result: ReviewResult) -> None:
    severity_order = {"low": 1, "medium": 2, "high": 3}
    max_severity = max(
        (severity_order[issue.severity] for issue in result.issues),
        default=0,
    )
    risk_level = severity_order[result.risk_level]

    if risk_level < max_severity:
        raise ValueError("整体风险等级不能低于最高问题等级")
```

Pydantic 主要验证结构和字段约束，不会自动理解全部业务含义。

### 3. 其他注意事项

- Structured Outputs 不能替代本地校验。
- 区分拒绝、截断、超时、限流、服务端错误和格式错误。
- 对可恢复错误设置有限重试次数，不要无限重试。
- 结构校验与业务规则校验分开实现。
- 不要把 API Key、密码、令牌等敏感信息写入 Prompt 或日志。
- API Key 必须保存在服务端环境变量中，不能放进 Vue 浏览器代码。

## 八、与此前 API 调用代码衔接

此前代码中的环境变量读取应为：

```python
API_KEY = os.getenv("LLM_API_KEY")
```

注意不要误写成 `os.getenv("LLM AP I_KEY")`。本课可以在原有 HTTPX 调用方式上增加 Schema 生成、结构化响应请求和 Pydantic 验证，不需要推翻原有架构。

## 九、课后练习

### 练习一：定义反馈分类模型

使用 Pydantic 定义 `FeedbackResult`：

- `category`：`bug`、`feature`、`complaint` 三选一。
- `priority`：`low`、`medium`、`high` 三选一。
- `summary`：反馈摘要。
- `keywords`：关键词字符串数组。

### 练习二：验证数据

```python
feedback = {
    "category": "bug",
    "priority": "high",
    "summary": "登录页面无法正常提交",
    "keywords": ["登录", "提交", "异常"],
}
```

验证合法数据，再把 `priority` 改成 `urgent`，观察错误。

### 练习三：生成 Schema

调用 `FeedbackResult.model_json_schema()`，阅读生成结果。

### 练习四：模拟异常

分别测试：不合法 JSON、缺少必填字段、字段类型错误、包含额外字段。分别捕获异常。

### 练习五：接入模型调用

把反馈分类功能接入此前的 LLMClient 流程。服务商支持 Structured Outputs 时使用 JSON Schema；否则使用服务商支持的 JSON Mode 或普通输出，并在本地严格验证。

## 十、本课总结

| 知识点 | 核心作用 |
|---|---|
| JSON | 程序间的数据交换格式 |
| JSON Schema | 描述 JSON 数据结构的规范 |
| JSON Mode | 主要约束输出为合法 JSON |
| Structured Outputs | 按指定 Schema 约束输出 |
| Pydantic | Python 运行时数据解析与验证 |
| `model_json_schema()` | 从 Pydantic 模型生成 Schema |
| `model_validate()` | 验证数据并构建模型对象 |
| `model_dump()` | 转换成 Python 字典 |
| `ValidationError` | 数据结构校验失败 |
| 业务规则校验 | 检查数据是否符合业务逻辑 |

完整链路：LLM API → JSON 解析 → Pydantic 验证 → 业务规则校验 → 可靠业务数据。

## 十一、下一课预告

**第十五课：Function Calling / Tool Calling（函数调用与工具调用）**

下一课将学习模型如何识别用户意图、选择已声明的工具、生成工具参数，由 Python 后端执行函数，再将工具结果交还模型。重点包括 Function Calling、Tool Schema、Python 函数执行、工具结果回传和工具权限控制。


---

## 十二、工程补充：让结构化输出更可靠

本节补充四个实际开发中容易遗漏的细节。它们不会改变前面的主线，但能帮助你避免把“能运行的示例”误认为“生产环境已经足够健壮”。

### 1. Pydantic 的严格模式（strict mode）

Pydantic 默认会在部分场景进行类型转换。例如，普通模式下，某些整数类型字段可能接受字符串 `"25"` 并将其转换为整数 `25`。这叫宽松（lax）验证。

如果希望输入类型必须严格匹配，可以启用严格模式：

```python
from pydantic import BaseModel, ConfigDict

class User(BaseModel):
    model_config = ConfigDict(strict=True)

    name: str
    age: int
```

此时：

```python
User(name="Tom", age=25)      # 通过
User(name="Tom", age="25")   # ValidationError
```

也可以只对单个字段设置严格约束，例如 `age: int = Field(strict=True)`。

选择严格模式还是宽松模式取决于业务。对于模型输出，严格模式通常更容易暴露类型不一致的问题；但不要把“严格”误解为“业务正确”，它仍然只负责数据类型和模型约束。

### 2. Pydantic Schema 不保证能原样用于所有服务商

`ReviewResult.model_json_schema()` 生成的是 JSON Schema，但不同模型服务商支持的 JSON Schema 子集可能不同。

实际接入时重点检查：

- 是否支持 `$defs` 和 `$ref` 等引用结构。
- 是否支持 `additionalProperties: false`。
- 是否要求对象的所有属性都出现在 `required` 中。
- 是否支持可空字段、数组约束、字符串长度等关键字。
- 是否要求特定的 `response_format` 外层结构。

某些严格结构化输出模式要求对象属性全部必填；如果业务上允许某字段为空，可能需要将它定义为“必填但允许 null”，而不是简单地省略该字段。具体写法以服务商支持的 Schema 规则为准。

因此，正确流程是：先定义 Pydantic 模型，再生成 Schema，最后按目标服务商的文档检查和适配。不要假定所有 OpenAI-compatible API 都支持同一套 Schema 特性。

### 3. JSON Mode 请求示例

部分 OpenAI-compatible Chat Completions 服务支持下面这种 JSON Mode 请求形式：

```python
payload = {
    "model": model,
    "messages": [
        {"role": "system", "content": "请只返回合法 JSON，不要添加 Markdown 代码围栏。"},
        {"role": "user", "content": "提取姓名 Tom 和年龄 25，返回 name 和 age 字段。"},
    ],
    "response_format": {
        "type": "json_object"
    },
}
```

`json_object` 通常只约束 JSON 格式，不等于按照某个完整 Schema 约束字段。拿到响应后仍然应该执行：

```python
data = json.loads(content)
user = User.model_validate(data)
```

不同服务商可能使用不同参数或不支持 JSON Mode，实际使用前需要核对文档。

### 4. 检查拒绝、空内容和截断响应

不能假设每次请求都会得到一段可解析的 JSON。实际处理时，至少应检查：

- HTTP 请求是否成功；
- `choices` 是否存在；
- `message` 是否存在；
- `content` 是否为空；
- 是否存在拒绝标记或拒绝原因；
- `finish_reason` 是否表示输出长度耗尽或其他非正常结束。

下面是一个基础的响应提取示例。具体字段仍需按服务商响应协议适配：

```python
def extract_message_content(result: dict) -> str:
    choices = result.get("choices") or []
    if not choices:
        raise ValueError("模型响应中没有 choices")

    choice = choices[0]
    message = choice.get("message") or {}

    if message.get("refusal"):
        raise ValueError("模型拒绝了本次请求")

    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("模型返回内容为空或不是文本")

    if choice.get("finish_reason") == "length":
        raise ValueError("模型输出可能被截断，请检查 token 限制")

    return content
```

上面只是基础防护，不是覆盖所有服务商的通用响应解析器。工具调用、多模态响应和部分服务商的拒绝格式可能不同，需要单独适配。

### 5. 三种校验不要混为一谈

| 层次 | 解决的问题 | 示例 |
|---|---|---|
| JSON 解析 | 文本是不是合法 JSON | `json.loads()` |
| Pydantic 校验 | 字段、类型、枚举和结构是否符合模型 | `model_validate()` |
| 业务规则校验 | 数据在业务语义上是否合理 | 整体风险等级不能低于最高问题等级 |

即使 API 使用 Structured Outputs，也不能省略后两层本地检查。模型生成的数据应始终被当作外部输入处理。
