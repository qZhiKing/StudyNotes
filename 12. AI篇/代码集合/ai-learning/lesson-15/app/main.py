from app.llm.chat import chat_with_tools


def main() -> None:
    answer = chat_with_tools(
        "帮我计算 15 * 15 和 25 * 25，并说去个位数是5相同的数相乘的规律"
    )
    print(answer)


if __name__ == "__main__":
    main()
