from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReviewIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(description="问题标题", min_length=1)
    severity: Literal["low", "medium", "high"]
    suggestion: str = Field(description="修改建议", min_length=1)


class ReviewResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_level: Literal["low", "medium", "high"]
    issues: list[ReviewIssue]
    summary: str


# raw_data = {
#     "risk_level": "medium",
#     "issues": [
#         {
#             "title": "缺少异常处理",
#             "severity": "high",
#             "suggestion": "为网络请求增加异常处理",
#         }
#     ],
#     "summary": "发现一个需要优先处理的问题",
# }

# bad_data = {
#     "risk_level": "critical",
#     "issues": [],
#     "summary": "风险等级不合法",
#     "unexpected": "额外字段",
# }


# result = ReviewResult.model_validate(raw_data)
# print(result.risk_level)
# print(result.issues[0].title)
