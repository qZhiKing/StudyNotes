# 第十五课：Function Calling / Tool Calling（函数调用与工具调用）

## 一、本课定位与学习目标

第十二课学习大模型 API 调用，第十三课学习 Prompt Engineering，第十四课学习结构化输出。本课进一步解决一个问题：如何让大模型通过应用后端调用真实功能。

学完本课，应能够：

1. 理解 Function Calling / Tool Calling 的工作原理。
2. 区分结构化输出与工具调用。
3. 编写 Tool Schema，向模型描述可用工具。
4. 使用 Python 定义、注册、校验和执行工具。
5. 理解 `tool_calls`、`tool_call_id` 和 `role=tool`。
6. 实现完整的工具调用循环。
7. 识别工具调用中的权限、安全、幂等、超时和异常处理问题。

## 二、什么是 Function Calling

假设用户提出：“查询一下北京今天的天气。”如果只调用普通聊天接口，模型可能根据训练知识生成一段看似合理的回答，但它并没有实时天气数据。

引入工具调用后，流程变为：

1. 用户提出问题。
2. 模型判断需要使用天气工具。
3. 模型返回工具名称和参数。
4. Python 后端验证请求并执行天气查询函数。
5. 后端把真实结果交还模型。
6. 模型根据结果组织自然语言回答。

**核心定义：模型负责判断调用意图并生成参数；应用后端负责验证请求、控制权限和执行函数。**

Function Calling 不意味着模型直接执行 Python 代码。模型通常只返回一条结构化的工具调用请求，真正执行发生在应用后端。

## 三、Function Calling 与 Structured Outputs 的区别

| 维度 | Structured Outputs | Function Calling |
|---|---|---|
| 核心目的 | 规范模型输出的数据结构 | 让应用根据模型请求调用功能 |
| 模型返回 | 结构化数据 | 工具调用请求及参数 |
| 是否要求执行函数 | 否 | 由后端执行 |
| 典型用途 | 分类、信息提取、审核结果 | 查询天气、计算、搜索、业务操作 |

例如，结构化输出可以返回 `{ "a": 100, "b": 200, "result": 300 }`。这只是模型生成的数据。工具调用则可以返回 `calculate` 工具及其参数，由 Python 后端实际计算。

一句话：结构化输出解决数据格式问题；Function Calling 解决由应用执行功能的问题。

## 四、Tool Schema：告诉模型有哪些工具

模型需要知道工具名称、用途、参数字段、参数类型和必填项。因此需要把工具定义传给模型。以 OpenAI-compatible Chat Completions 风格为例：

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "需要查询天气的城市名称"
                    }
                },
                "required": ["city"],
                "additionalProperties": False
            }
        }
    }
]
```

关键字段：

- `type: function`：声明这是函数工具。
- `function.name`：工具名称，后续调用请求会引用它。
- `description`：说明工具用途，帮助模型判断何时使用。
- `parameters`：通常采用 JSON Schema 描述参数。
- `properties`：参数字段定义。
- `required`：必填字段。
- `additionalProperties`：是否允许额外字段。

工具描述应明确、具体，避免工具之间职责重叠。Schema 有助于模型生成符合预期的参数，但**不能替代后端的运行时校验和权限检查**。

## 五、使用 Python 定义工具函数

工具本身就是普通 Python 函数：

```python
def calculate(a: float, b: float, operation: str) -> float:
    if operation == "add":
        return a + b
    if operation == "subtract":
        return a - b
    if operation == "multiply":
        return a * b
    if operation == "divide":
        if b == 0:
            raise ValueError("除数不能为零")
        return a / b
    raise ValueError("不支持的运算类型")
```

工具 Schema 示例：

```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "执行基础数学运算",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "第一个数字"},
                    "b": {"type": "number", "description": "第二个数字"},
                    "operation": {
                        "type": "string",
                        "enum": ["add", "subtract", "multiply", "divide"]
                    }
                },
                "required": ["a", "b", "operation"],
                "additionalProperties": False
            }
        }
    }
]
```

现在有两部分：`calculate()` 是实际业务函数；`tools` 是给模型看的工具说明。两者还需要通过注册表和执行分发逻辑连接起来。

## 六、工具注册与分发

工具数量增加后，不宜在业务代码中到处写条件判断。可以维护一个明确的工具注册表：

```python
TOOL_REGISTRY = {
    "calculate": calculate
}
```

它建立“工具名称 → Python 函数”的映射。

Python 的 `**` 可以把字典解包为关键字参数：

```python
def example(a, b):
    return a + b

args = {"a": 100, "b": 200}
result = example(**args)
```

模型返回的 arguments 通常是 JSON 字符串，可用 `json.loads()` 转成 Python 字典。但不能在没有校验的情况下直接执行：

```python
import json


def execute_tool(tool_name: str, arguments: str):
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"未知工具: {tool_name}")

    args = json.loads(arguments)
    function = TOOL_REGISTRY[tool_name]
    return function(**args)
```

上面仅用于解释注册和分发概念。生产实现还必须做参数模型校验、用户权限检查、超时和异常隔离。

## 七、完整工具调用协议

### 7.1 第一次请求：把工具列表交给模型

以 OpenAI Python SDK 的 Chat Completions 风格为例：

```python
response = client.chat.completions.create(
    model="your-model",
    messages=[
        {"role": "user", "content": "帮我计算 100 + 200"}
    ],
    tools=tools,
    tool_choice="auto"
)
```

`tool_choice` 常见策略：

- `auto`：模型自行决定是否调用工具。
- `none`：不调用工具。
- `required`：要求模型调用工具（需确认具体服务商和模型支持）。

工具调用协议和参数支持存在服务商差异，实际项目应以所用模型的 API 文档为准。

### 7.2 模型返回 `tool_calls`

模型可能返回类似结构：

```json
{
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": null,
        "tool_calls": [
          {
            "id": "call_123",
            "type": "function",
            "function": {
              "name": "calculate",
              "arguments": "{\"a\":100,\"b\":200,\"operation\":\"add\"}"
            }
          }
        ]
      },
      "finish_reason": "tool_calls"
    }
  ]
}
```

需要关注：

- `tool_calls`：本次响应提出的工具调用列表。
- `id`：工具调用 ID，用于关联执行结果。
- `function.name`：工具名称。
- `function.arguments`：工具参数，常见形式为 JSON 字符串。
- `finish_reason == "tool_calls"`：表示模型响应以工具调用结束。

一次响应可能包含多个工具调用，不要假设列表中永远只有一个。

### 7.3 后端执行工具

```python
message = response.choices[0].message

for tool_call in message.tool_calls or []:
    tool_name = tool_call.function.name
    arguments = tool_call.function.arguments

    result = execute_tool(
        tool_name=tool_name,
        arguments=arguments
    )
```

模型只给出工具名称和参数。后端通过注册表查找函数，再决定是否允许执行。

### 7.4 将结果交还模型

工具执行完成后，需要把工具结果追加到消息历史中：

```python
messages.append({
    "role": "tool",
    "tool_call_id": tool_call.id,
    "content": "300"
})
```

其中：

- `role: tool` 表示消息来自工具执行结果。
- `tool_call_id` 必须对应此前模型提出的工具调用 ID。
- `content` 是工具执行结果，通常序列化为字符串。

同时需要保留模型此前返回的 assistant 工具调用消息。随后再次请求模型，模型才能根据工具结果生成最终回答。

### 7.5 完整流程

1. 用户消息进入后端。
2. 后端把 `messages` 和 `tools` 发给模型。
3. 模型返回普通文本或 `tool_calls`。
4. 如果没有工具调用，返回最终文本。
5. 如果有工具调用，后端检查工具是否在白名单中。
6. 解析参数并使用 Pydantic 校验。
7. 执行对应 Python 函数。
8. 使用 `role=tool` 和对应 `tool_call_id` 回传结果。
9. 再次请求模型，直到模型返回最终回答或达到调用上限。

## 八、使用 Pydantic 校验工具参数

模型输出是不可信输入。即使 Schema 已传给模型，也可能出现错误参数、额外字段或不符合业务规则的值。

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class CalculateArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    a: float = Field(description="第一个数字")
    b: float = Field(description="第二个数字")
    operation: Literal["add", "subtract", "multiply", "divide"]
```

执行前验证：

```python
def execute_calculate(arguments: str):
    args_dict = json.loads(arguments)
    args = CalculateArgs.model_validate(args_dict)

    return calculate(
        a=args.a,
        b=args.b,
        operation=args.operation
    )
```

`BaseModel` 定义数据模型；`Field` 描述字段；`Literal` 限制可选值；`extra="forbid"` 拒绝未声明字段；`strict=True` 启用严格类型校验。

Pydantic 负责结构、类型和声明式约束。它不能代替业务权限判断。例如用户是否有权查看其他人的订单，必须由后端根据已认证的用户身份和业务规则判断。

## 九、工具调用的安全与可靠性

### 9.1 禁止执行任意模型代码

绝对不要把模型输出直接交给 `eval()` 或 `exec()`。模型输出是不可信数据。应采用明确的工具白名单和固定函数映射。

### 9.2 工具白名单

```python
TOOL_REGISTRY = {
    "calculate": calculate
}

if tool_name not in TOOL_REGISTRY:
    raise ValueError("不允许调用该工具")
```

模型不能仅凭生成一个函数名，就让后端执行任意功能。

### 9.3 权限控制

涉及用户数据、订单、支付、删除和修改的工具，应由后端基于认证身份检查权限。不能把权限判断交给模型，也不能信任模型传来的 `user_id`、`is_admin` 等身份字段。

推荐流程：用户身份认证 → 工具权限检查 → 参数校验 → 业务规则校验 → 执行函数。

对有副作用的操作，通常还需要用户二次确认、审批或其他业务授权机制。

### 9.4 超时与异常

工具可能访问第三方 API、数据库或内部服务。应设置连接和读取超时，并处理网络错误、HTTP 错误、参数错误、服务不可用和异常响应。

```python
import httpx


def get_weather(city: str):
    response = httpx.get(
        "https://example.com/weather",
        params={"city": city},
        timeout=5.0
    )
    response.raise_for_status()
    return response.json()
```

这里的 `example.com` 是占位地址，不是真实天气服务。

### 9.5 幂等性

查询通常可以重复执行；创建订单、支付、发送短信、删除数据等操作重复执行可能产生副作用。此类工具应考虑幂等键、请求去重、业务状态检查和人工确认。

### 9.6 调用轮数和资源限制

为单次请求设置最大工具调用轮数、单轮最大工具数量、工具执行超时、整体请求超时和失败次数上限，避免无限循环、成本失控和资源耗尽。

### 9.7 错误信息边界

可以向模型返回可处理的通用错误，例如“工具执行失败”或“参数不合法”，但不要把数据库连接串、密钥、内部堆栈、服务器路径等敏感信息暴露给模型或用户。详细异常应写入受控日志。

## 十、完整 Python 教学示例

以下示例展示关键流程。使用 OpenAI Python SDK 的 Chat Completions 风格；模型名称、Base URL 和工具调用支持需按实际服务商调整。示例省略了生产环境中的鉴权、日志、速率限制和完整错误分类。

```python
import json
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, ConfigDict


class CalculateArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    a: float
    b: float
    operation: Literal["add", "subtract", "multiply", "divide"]


def calculate(a: float, b: float, operation: str):
    if operation == "add":
        return a + b
    if operation == "subtract":
        return a - b
    if operation == "multiply":
        return a * b
    if operation == "divide":
        if b == 0:
            raise ValueError("除数不能为零")
        return a / b
    raise ValueError("不支持的运算类型")


TOOL_REGISTRY = {"calculate": calculate}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "执行加减乘除运算",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                    "operation": {
                        "type": "string",
                        "enum": ["add", "subtract", "multiply", "divide"]
                    }
                },
                "required": ["a", "b", "operation"],
                "additionalProperties": False
            }
        }
    }
]


def execute_tool(tool_name: str, arguments: str):
    if tool_name != "calculate":
        raise ValueError("未知工具")

    data = json.loads(arguments)
    args = CalculateArgs.model_validate(data)

    return TOOL_REGISTRY[tool_name](
        a=args.a,
        b=args.b,
        operation=args.operation
    )


client = OpenAI()  # 从环境变量读取 API Key；不要硬编码密钥


def chat_with_tools(user_input: str) -> str:
    messages = [{"role": "user", "content": user_input}]
    max_tool_rounds = 5

    for _ in range(max_tool_rounds + 1):
        response = client.chat.completions.create(
            model="your-model",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message
        messages.append(assistant_message.model_dump(exclude_none=True))

        if not assistant_message.tool_calls:
            return assistant_message.content or ""

        for tool_call in assistant_message.tool_calls:
            try:
                result = execute_tool(
                    tool_name=tool_call.function.name,
                    arguments=tool_call.function.arguments
                )
                tool_content = json.dumps(
                    {"success": True, "data": result},
                    ensure_ascii=False
                )
            except Exception:
                # 详细异常写日志；不要把内部细节直接暴露出去
                tool_content = json.dumps(
                    {"success": False, "error": "工具执行失败"},
                    ensure_ascii=False
                )

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_content
            })

    raise RuntimeError("工具调用轮数超过限制")


if __name__ == "__main__":
    print(chat_with_tools("帮我计算 100 + 200"))
```

这是便于理解协议的教学示例。生产环境还应处理模型 API 异常、JSON 解析错误、Pydantic `ValidationError`、工具超时、工具权限、并发策略和服务商差异。对于多工具并发执行，也要评估工具是否有依赖关系及副作用，不能盲目并行。

## 十一、工具调用与 Agent 的区别

Function Calling 是模型与应用之间的工具交互机制。Agent 通常在此基础上进一步加入任务规划、多步骤执行、状态管理、工具组合、结果评估和重新规划。

- Function Calling：模型能够请求调用工具。
- Agent：围绕目标组织模型和工具，完成多步骤任务。

工具函数可以调用数据库、第三方 API、内部服务或其他受控业务能力。Function Calling 没有取代后端 API，而是在应用中增加了模型参与的工具选择和参数生成环节。

## 十二、推荐项目结构

```text
ai_app/
├── main.py
├── config.py
├── llm/
│   ├── client.py
│   └── chat.py
├── tools/
│   ├── registry.py
│   ├── calculator.py
│   └── weather.py
├── schemas/
│   └── tool_schemas.py
└── tests/
    ├── test_calculator.py
    └── test_tool_registry.py
```

- `client.py`：初始化和封装大模型客户端。
- `chat.py`：管理消息历史和工具调用循环。
- `registry.py`：工具注册、查找和分发。
- `calculator.py`、`weather.py`：具体工具业务逻辑。
- `tool_schemas.py`：管理提供给模型的工具 Schema。
- `tests/`：测试参数校验、工具执行和异常处理。

这是推荐组织方式，不是唯一标准。项目规模扩大后，可以进一步拆分权限、审计、工具执行器和服务层。

## 十三、本课知识总结

| 知识点 | 必须掌握的内容 |
|---|---|
| Function Calling | 模型提出工具调用请求，后端执行 |
| Tool Schema | 描述工具名称、用途和参数 |
| `tool_calls` | 模型返回的工具调用列表 |
| `tool_call_id` | 关联工具请求与执行结果 |
| `role=tool` | 向模型提交工具执行结果 |
| Tool Registry | 工具名称到 Python 函数的映射 |
| Pydantic | 对模型生成的参数进行运行时校验 |
| 安全控制 | 白名单、权限、参数校验和执行限制 |
| 工程可靠性 | 超时、异常、幂等和调用次数限制 |

本课最重要的一句话：**大模型负责决定调用意图，Python 后端负责控制实际执行。** 不要让模型直接控制程序执行权限。

## 十四、课后练习

### 练习一：实现计算器工具

- [ ] 定义 `calculate` 函数。
- [ ] 支持加、减、乘、除。
- [ ] 使用 Pydantic 校验参数。
- [ ] 拒绝不支持的运算类型。
- [ ] 处理除数为零。

### 练习二：实现工具注册表

- [ ] 创建 `TOOL_REGISTRY`。
- [ ] 注册 `calculate`。
- [ ] 根据工具名称查找函数。
- [ ] 对不存在的工具返回明确错误。

### 练习三：接入大模型

- [ ] 将工具 Schema 传递给模型。
- [ ] 解析模型返回的 `tool_calls`。
- [ ] 执行 Python 工具。
- [ ] 将结果以 `role=tool` 和正确的 `tool_call_id` 回传。
- [ ] 获取模型最终回答。

### 练习四：思考工程安全

如果模型请求调用 `delete_user`，但当前登录用户没有删除用户的权限，后端应该如何处理？正确方向是后端拒绝执行，并返回经过控制的错误信息；不能因为模型提出调用请求就直接执行。

## 十五、下一课预告

第十六课：**Embedding 与向量表示**。

将学习：

- 什么是 Embedding？
- 为什么文本可以转换为向量？
- Token Embedding 和文本 Embedding 有什么区别？
- 向量维度代表什么？
- 余弦相似度如何计算？
- 如何利用向量衡量文本语义相似度？

这些知识将为后续向量数据库和 RAG 打下基础。

---

## 补充说明

本课代码以 OpenAI-compatible Chat Completions 工具调用格式为教学示例。不同服务商可能在请求字段、响应结构、工具选择策略、并行工具调用和 JSON Schema 子集方面存在差异。接入实际服务前，应核对对应服务商的最新 API 文档。
