from app.llm_client import LLMClient


def main():
    llm = LLMClient()

    messages = [
        {
            "role": "system",
            "content": "你是一个专业的 Python 助手",
        },
        {
            "role": "user",
            "content": "请解释一下 Python 中的 class",
        },
    ]

    answer = llm.chat(messages)

    print(answer)


if __name__ == "__main__":
    main()
