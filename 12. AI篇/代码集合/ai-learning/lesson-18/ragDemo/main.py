from ragDemo.app.generation import answer_question
from ragDemo.app.ingestion import index_document

# 替换成第十二课中实际的 LLMClient 模块
from ragDemo.app.llm_client import LLMClient

if __name__ == "__main__":
    count = index_document(
        "ragDemo/data/leave_policy.txt", document_id="leave-policy-001"
    )

    print(f"本次处理文本块数量：{count}")

    llm_client = LLMClient()

    question = "员工每年有多少天带薪年假？"

    result = answer_question(question, llm_client)

    print("回答：")
    print(result["answer"])

    print("来源：")
    print(result["sources"])
