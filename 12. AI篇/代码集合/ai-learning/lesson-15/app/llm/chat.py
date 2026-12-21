import json
import logging
from typing import Any

from app.config import MODEL
from app.llm.client import client
from app.tools.registry import TOOLS, execute_tool

logger = logging.getLogger(__name__)


def chat_with_tools(user_input: str) -> str:
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_input}]
    max_tool_rounds = 5

    for tool_round in range(max_tool_rounds + 1):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        assistant_message = response.choices[0].message
        messages.append(assistant_message.model_dump(exclude_none=True))
        print(f"assistant_message: {assistant_message.model_dump(exclude_none=True)}")
        if not assistant_message.tool_calls:
            return assistant_message.content or ""

        if tool_round == max_tool_rounds:
            raise RuntimeError("工具调用轮数超过限制")

        for tool_call in assistant_message.tool_calls:
            try:
                result = execute_tool(
                    tool_name=tool_call.function.name,
                    arguments=tool_call.function.arguments,
                )
                tool_content = json.dumps(
                    {"success": True, "data": result},
                    ensure_ascii=False,
                )
            except Exception:
                logger.exception("工具执行失败: %s", tool_call.function.name)
                tool_content = json.dumps(
                    {"success": False, "error": "工具执行失败"},
                    ensure_ascii=False,
                )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_content,
                }
            )

    raise RuntimeError("工具调用轮数超过限制")
