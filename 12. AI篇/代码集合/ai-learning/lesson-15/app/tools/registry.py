import json
from collections.abc import Callable
from typing import Any

from app.schemas.tool_schemas import CalculateArgs
from app.tools.calculator import calculate
from pydantic import BaseModel

TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    "calculate": calculate,
}

TOOL_ARGUMENT_MODELS: dict[str, type[BaseModel]] = {
    "calculate": CalculateArgs,
}

TOOL_DESCRIPTIONS = {
    "calculate": "执行加减乘除运算",
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": TOOL_DESCRIPTIONS[name],
            "parameters": TOOL_ARGUMENT_MODELS[name].model_json_schema(),
        },
    }
    for name in TOOL_REGISTRY
]


def execute_tool(tool_name: str, arguments: str) -> Any:
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"未知工具: {tool_name}")

    args_data = json.loads(arguments)
    args = TOOL_ARGUMENT_MODELS[tool_name].model_validate(args_data)
    return TOOL_REGISTRY[tool_name](**args.model_dump())
