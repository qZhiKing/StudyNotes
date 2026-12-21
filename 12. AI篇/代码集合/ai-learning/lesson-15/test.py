import json
from typing import Literal
from pydantic import BaseModel, ConfigDict
from openai import OpenAI
from app.config import API_KEY, BASE_URL, MODEL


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

tools = [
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
                        "enum": ["add", "subtract", "multiply", "divide"],
                    },
                },
                "required": ["a", "b", "operation"],
                "additionalProperties": False,
            },
        },
    }
]


def execute_tool(tool_name: str, arguments: str):
    if tool_name != "calculate":
        raise ValueError("未知工具")

    args_data = json.loads(arguments)
    args = CalculateArgs.model_validate(args_data)

    return TOOL_REGISTRY[tool_name](a=args.a, b=args.b, operation=args.operation)


client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    timeout=30.0,
    max_retries=2,
)


def chat_with_tools(user_input: str):
    messages = [{"role": "user", "content": user_input}]

    max_tool_rounds = 5

    for _ in range(max_tool_rounds + 1):
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=tools, tool_choice="auto"
        )

        assistant_message = response.choices[0].message

        # 保留模型的完整 assistant 消息
        messages.append(assistant_message.model_dump(exclude_none=True))

        # 没有工具调用，说明模型已经返回普通回答
        if not assistant_message.tool_calls:
            return assistant_message.content or ""

        # 执行本轮所有工具调用
        for tool_call in assistant_message.tool_calls:
            try:
                result = execute_tool(
                    tool_name=tool_call.function.name,
                    arguments=tool_call.function.arguments,
                )

                tool_content = json.dumps(
                    {"success": True, "data": result}, ensure_ascii=False
                )

            except Exception as exc:
                # 生产环境不要直接把内部异常、堆栈和敏感信息暴露给模型
                tool_content = json.dumps(
                    {"success": False, "error": "工具执行失败"}, ensure_ascii=False
                )

            messages.append(
                {"role": "tool", "tool_call_id": tool_call.id, "content": tool_content}
            )

    raise RuntimeError("工具调用轮数超过限制")


answer = chat_with_tools("帮我计算 100 + 200")

print(answer)
