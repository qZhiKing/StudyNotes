from app.llm_client import LLMClient
from app.prompts import (
    SYSTEM_PROMPT,
    build_explain_prompt,
)


def main():
    llm = LLMClient()

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": build_explain_prompt("Python 中的 异步编程"),
        },
    ]

    answer = llm.chat(messages)

    print(answer)


if __name__ == "__main__":
    main()
