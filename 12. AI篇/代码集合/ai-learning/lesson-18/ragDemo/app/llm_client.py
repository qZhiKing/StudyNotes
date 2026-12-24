from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    OpenAI,
    RateLimitError,
)
from ragDemo.app.config import API_KEY, BASE_URL, MODEL


class LLMClient:
    def __init__(self):
        if not API_KEY or not BASE_URL or not MODEL:
            raise ValueError("缺少必要的模型 API 配置")

        self.client = OpenAI(
            api_key=API_KEY,
            base_url=BASE_URL,
            timeout=30.0,
            max_retries=2,
        )

        self.model = MODEL

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
    ) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
            )

            content = response.choices[0].message.content

            return content or ""

        except RateLimitError as error:
            raise RuntimeError("模型调用频率超限，请稍后重试") from error

        except APITimeoutError as error:
            raise RuntimeError("模型请求超时") from error

        except APIConnectionError as error:
            raise RuntimeError("无法连接模型服务") from error

        except APIStatusError as error:
            raise RuntimeError(
                f"模型服务返回错误，HTTP 状态码：{error.status_code}"
            ) from error
