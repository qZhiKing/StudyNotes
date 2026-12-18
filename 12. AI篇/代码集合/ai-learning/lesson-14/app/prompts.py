# SYSTEM_PROMPT = """
# 你是一名专业的技术学习助手。

# 回答要求：
# 1. 使用中文。
# 2. 解释准确、清晰。
# 3. 适合有前端开发经验的初学者。
# 4. 优先使用简单代码示例。
# 5. 如果信息不足，请明确说明。
# """


# def build_explain_prompt(topic: str, background: str = "有 JavaScript 基础") -> str:

#     return f"""
#             请解释以下技术主题：

#             主题：{topic}

#             学习者背景：{background}

#             请按照以下结构回答：

#             1. 核心概念
#             2. 工作原理
#             3. 简单代码示例
#             4. 与 JavaScript/TypeScript 的对比
#             5. 常见误区
#             """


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
