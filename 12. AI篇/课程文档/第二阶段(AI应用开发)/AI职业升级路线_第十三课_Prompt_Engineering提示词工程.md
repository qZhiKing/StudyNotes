# 第十三课：Prompt Engineering（提示词工程）

第二阶段 · 第二课 | AI 应用开发 | Python 实战

## 一、本课学习目标

完成本课后，你应该能够：

1. 理解 Prompt 的基本组成和作用。
2. 区分 System Prompt、User Prompt 和 Assistant Message。
3. 掌握 Zero-shot、One-shot、Few-shot 提示方法。
4. 学会使用角色、任务、上下文、约束和输出格式组织提示词。
5. 理解为什么提示词需要结构化设计。
6. 使用 Python 字符串、函数参数和模板管理 Prompt。
7. 将 Prompt 与上一课的 `LLMClient` 结合，构建可复用的提示词模块。

## 二、Prompt 是什么？

Prompt 通常翻译为提示词或提示语，是提供给大模型的输入指令和上下文。它用于告诉模型要扮演什么角色、完成什么任务、参考哪些信息、遵守哪些规则，以及采用什么格式回答。

可以把 Prompt 理解为开发者与大模型之间的任务说明书。

例如，简单提示词：

```text
请总结下面这段文章。
```

更明确的提示词：

```text
你是一名专业的技术文档分析助手。

任务：总结下面的技术文章。
要求：
1. 提取文章的核心观点。
2. 总结关键技术概念。
3. 不要添加原文没有提及的信息。
4. 使用中文回答。
5. 最终输出不超过 300 字。

文章：
{{article}}
```

大模型根据输入上下文预测后续 Token。Prompt 会影响模型可见的上下文，进而影响生成结果的概率分布。Prompt Engineering 不是修改模型参数，而是更合理地组织输入，引导模型完成目标任务。它不能保证模型永远正确，也不能替代事实核验和程序校验。

## 三、Chat API 中的消息角色

上一课使用的 Chat Completions API 通过 `messages` 数组传递对话上下文。常见角色包括：

| 角色 | 作用 |
|---|---|
| `system` | 提供较高层级的行为指引、任务边界和全局规则；具体优先级仍以模型/API 规范为准 |
| `user` | 提供用户问题、输入数据或本轮任务 |
| `assistant` | 表示助手此前的回答，也可用于提供示例对话上下文 |
| `tool` | 某些工具调用流程中用于承载工具执行结果 |

示例：

```python
messages = [
    {"role": "system", "content": "你是一名专业的 Python 助手。回答要准确、简洁。"},
    {"role": "user", "content": "解释一下 Python 的字典。"},
]
```

System Prompt 通常用于定义相对稳定的助手行为；User Prompt 通常承载每次变化的具体需求和数据。不要把 API 的消息角色误认为模型拥有永久记忆。对于无状态请求，应用仍需在后续请求中提供必要的历史上下文。

## 四、一个好 Prompt 的常见组成

可以用以下结构组织复杂任务：

1. **角色（Role）**：模型应以什么专业身份或视角处理任务。
2. **任务（Task）**：明确要求模型完成什么。
3. **上下文（Context）**：提供背景、业务信息和输入材料。
4. **约束（Constraints）**：说明范围、禁区、长度、语言和判断标准。
5. **输出格式（Output Format）**：规定回答结构，例如列表、Markdown、JSON 等。
6. **示例（Examples）**：在需要时提供输入与期望输出的样例。

示例：

```text
角色：你是一名资深 Vue 3 工程师。
任务：检查给定代码中的潜在问题。
上下文：项目使用 Vue 3、TypeScript 和 Element Plus。
约束：只指出能够从代码中判断的问题；不确定时明确说明；不要臆造文件或接口。
输出格式：按“问题位置、问题原因、建议修改”三部分输出。
待检查代码：
{{code}}
```

不是每个任务都需要写满所有部分。简单问题可以使用短 Prompt；任务越复杂、错误成本越高，越需要明确输入、边界和输出要求。

## 五、Zero-shot、One-shot 与 Few-shot

### 1. Zero-shot

不给模型示例，直接描述任务。

```text
请判断以下反馈属于正面、负面还是中性，并说明理由：
“页面加载速度很快，操作也很顺畅。”
```

适合任务简单、模型已有足够通用能力的场景。

### 2. One-shot

提供一个示例，让模型参考示例理解任务和输出形式。

```text
请将用户反馈分类为正面或负面。
示例：
反馈：页面经常崩溃。
分类：负面

现在分类：
反馈：页面加载速度很快。
分类：
```

### 3. Few-shot

提供多个示例，展示不同输入与期望输出之间的对应关系。

```text
请将反馈分类为正面、负面或中性。

示例一：
反馈：功能很好用。
分类：正面

示例二：
反馈：经常无法登录。
分类：负面

示例三：
反馈：我今天第一次使用这个功能。
分类：中性

现在分类：
反馈：操作步骤太复杂了。
分类：
```

| 方法 | 示例数量 | 适用场景 |
|---|---:|---|
| Zero-shot | 0 | 简单、常见任务 |
| One-shot | 1 | 需要展示目标格式或规则 |
| Few-shot | 多个 | 分类边界复杂、输出一致性要求较高 |

示例应具有代表性、彼此一致，并覆盖容易混淆的情况。示例质量差时，Few-shot 也可能把错误模式教给模型。

## 六、常见提示词设计技巧

### 1. 明确任务，不要只给宽泛目标

较弱：

```text
帮我优化这段代码。
```

较好：

```text
请检查下面的 TypeScript 函数，重点关注空值处理、异常处理和类型安全。
请先列出问题，再给出修改后的代码，并解释每项修改的原因。
```

### 2. 提供必要上下文

模型不知道你的项目约定、业务规则或隐藏文件。需要它考虑的信息应明确提供，不能假设模型自动知道。

### 3. 将复杂任务拆分

例如代码审查可以拆为：理解代码意图、识别问题、评估影响、提出修改、输出结果。可以要求模型按步骤给出可验证的结果，但不必要求它暴露内部思维链；要求简明结论和依据即可。

### 4. 写清楚边界

例如：

```text
只根据提供的材料回答。
材料中没有的信息，请回答“材料未提供”，不要猜测。
```

### 5. 指定输出格式

例如：

```text
请使用以下 Markdown 结构：
## 结论
## 发现的问题
## 修改建议
```

提示词中要求 JSON 并不等于输出一定是合法 JSON。生产环境需要使用结构化输出能力（如果服务支持）并在程序侧校验；下一课会专门学习 JSON Schema 和 Pydantic。

### 6. 避免互相冲突的指令

例如同时要求“详细解释每个细节”和“回答不超过 20 个字”，会造成目标冲突。应明确优先级，或拆成不同任务。

## 七、Python 补充：字符串、函数参数与模板

### 1. f-string

Python 的 f-string 可以把变量插入字符串：

```python
name = "Python"
prompt = f"请介绍一下{name}。"
print(prompt)
```

### 2. 函数参数

```python
def build_prompt(topic: str, audience: str = "初学者") -> str:
    return f"请面向{audience}介绍{topic}，并给出一个简单示例。"

prompt = build_prompt("FastAPI")
```

`topic` 是必需参数，`audience` 有默认值。调用者可以覆盖默认值：

```python
prompt = build_prompt("FastAPI", audience="有 JavaScript 基础的开发者")
```

### 3. 多行字符串

```python
system_prompt = """
你是一名技术学习助手。
回答应准确、清晰，并优先使用示例解释概念。
"""
```

三引号可以创建多行字符串，适合编写较长 Prompt。

### 4. 用函数构建模板

```python
def build_code_review_prompt(code: str, language: str = "TypeScript") -> str:
    return f"""
你是一名资深软件工程师。
请检查下面的 {language} 代码。
重点关注：类型安全、异常处理和边界条件。
如果无法从代码确认某个问题，请明确说明。

代码：
```{language.lower()}
{code}
```

请按“问题、原因、建议”组织回答。
"""
```

注意：如果用户输入本身包含类似指令的文本，应把它视为待分析数据，而不是自动提升为系统指令。对于不可信输入，要在 Prompt 中清晰划分数据边界，并在应用层做权限控制和输入处理。

## 八、将 Prompt 与 LLMClient 结合

建议项目结构：

```text
lesson-13/
├── .env
└── app/
    ├── __init__.py
    ├── config.py
    ├── llm_client.py
    ├── prompts.py
    └── main.py
```

`app/prompts.py`：

```python
SYSTEM_PROMPT = """
你是一名专业的技术学习助手。
回答应准确、清晰，适合有前端开发经验的初学者。
如果信息不足，请明确指出，不要编造。
"""


def build_explain_prompt(topic: str, background: str = "有 JavaScript 基础") -> str:
    return f"""
请解释以下技术主题：{topic}
学习者背景：{background}
要求：
1. 先解释核心概念。
2. 再给出一个简单示例。
3. 对比 JavaScript/TypeScript 中相似的概念（如果存在）。
4. 最后总结常见误区。
"""
```

`app/main.py`：

```python
from app.llm_client import LLMClient
from app.prompts import SYSTEM_PROMPT, build_explain_prompt


def main() -> None:
    llm = LLMClient()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": build_explain_prompt("Python 的异步编程"),
        },
    ]

    answer = llm.chat(messages)
    print(answer)


if __name__ == "__main__":
    main()
```

这里假设复用第十二课中已经实现的 `LLMClient`。不同模型服务对参数和消息格式的支持可能不同，应以实际服务文档为准。

## 九、Prompt 的工程化管理

实际项目中，不建议把所有 Prompt 都散落在业务代码里。可以按功能拆分：

```text
app/
├── prompts/
│   ├── customer_service.py
│   ├── code_review.py
│   └── summarization.py
├── services/
│   └── chat_service.py
└── main.py
```

工程实践建议：

1. Prompt 与业务逻辑分离，方便修改和测试。
2. 为重要 Prompt 添加版本号或变更记录。
3. 保存代表性测试输入，比较修改前后的输出。
4. 不要把密钥、密码或不必要的个人敏感信息写入 Prompt。
5. 将用户输入视为不可信数据，不能仅依赖 Prompt 防御 Prompt Injection。
6. 对模型输出进行程序校验，不能把模型回答直接当成可信指令执行。
7. 记录模型名称、Prompt 版本、耗时和 Token 用量，便于排查质量与成本问题。

## 十、本课总结

本课的核心内容：

- Prompt 是提供给模型的任务指令和上下文。
- System、User、Assistant 是对话中常见的消息角色。
- Zero-shot 不提供示例，One-shot 提供一个示例，Few-shot 提供多个示例。
- 一个清晰的 Prompt 通常包含角色、任务、上下文、约束和输出格式。
- Python 的 f-string、多行字符串和函数可以帮助我们构建动态 Prompt。
- Prompt 应与业务代码分离，并配合程序校验、测试和版本管理。

最重要的认识：Prompt Engineering 不是堆砌复杂话术，而是把任务、上下文、边界和输出要求表达清楚，并通过测试验证效果。

## 十一、课后练习

### 练习一：改写模糊 Prompt

把“帮我写一个 Python 爬虫”改写为包含角色、任务、上下文、约束和输出格式的 Prompt。注意只要求合法、合规的数据访问，不要绕过访问控制。

### 练习二：Zero-shot 与 Few-shot 对比

设计一个用户反馈分类任务，分别使用 Zero-shot 和 Few-shot 提示词，比较两种方式的分类一致性。

### 练习三：Python Prompt 模板

创建 `prompts.py`，编写一个 `build_explain_prompt(topic, audience)` 函数，并在 `main.py` 中调用第十二课的 `LLMClient`。

### 练习四：增加边界约束

给提示词增加规则：只能依据用户提供的材料回答；材料缺失时明确说明；不要编造来源。测试模型是否遵循规则，并记录失败案例。

## 十二、下一课预告

第十四课：结构化输出与 JSON Schema。

我们将学习如何让模型返回程序可以稳定处理的数据，而不只是自然语言文本，包括 JSON Mode、JSON Schema、Pydantic 类型校验，以及输出解析和容错。
