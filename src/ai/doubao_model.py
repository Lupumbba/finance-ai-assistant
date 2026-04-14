"""
豆包 (Doubao / Volcengine) 模型实现
"""
import httpx

from config.settings import settings
from src.ai.base import AIModelBase, ChatMessage, AIResponse
from src.utils.logger import logger

# 豆包 API 端点（OpenAI 兼容格式）
DOUBAO_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"


class DoubaoModel(AIModelBase):
    """豆包 (Volcengine/ByteDance) 模型"""

    def __init__(self):
        self._api_key: str = settings.doubao_api_key

    @property
    def provider_name(self) -> str:
        return "doubao"

    @property
    def model_name(self) -> str:
        return settings.doubao_model

    def chat(
        self,
        messages: list[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求到豆包 API"""
        try:
            formatted_messages = [
                {"role": msg.role, "content": msg.content} for msg in messages
            ]

            logger.debug(
                "Doubao 请求: model=%s, messages=%d, temperature=%s",
                self.model_name,
                len(formatted_messages),
                temperature,
            )

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            }
            payload = {
                "model": self.model_name,
                "messages": formatted_messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }

            with httpx.Client(timeout=60.0) as client:
                response = client.post(
                    DOUBAO_API_URL,
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

            # 解析 OpenAI 兼容格式的响应
            content = ""
            choices = data.get("choices", [])
            if choices:
                content = choices[0].get("message", {}).get("content", "")

            usage_info = {}
            usage = data.get("usage", {})
            if usage:
                usage_info = {
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get("completion_tokens", 0),
                    "total_tokens": usage.get("total_tokens", 0),
                }

            logger.info(
                "Doubao 响应成功: model=%s, tokens=%s",
                self.model_name,
                usage_info.get("total_tokens", "N/A"),
            )

            return AIResponse(
                content=content,
                model=self.model_name,
                provider=self.provider_name,
                usage=usage_info,
            )

        except httpx.ConnectError as e:
            logger.error("Doubao 连接失败: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Doubao 连接失败: {e}",
            )
        except httpx.TimeoutException as e:
            logger.error("Doubao 请求超时: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Doubao 请求超时: {e}",
            )
        except httpx.HTTPStatusError as e:
            logger.error(
                "Doubao HTTP 错误: status=%d, detail=%s",
                e.response.status_code,
                e,
            )
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Doubao HTTP 错误 {e.response.status_code}: {e}",
            )
        except Exception as e:
            logger.error("Doubao 请求异常: %s", e, exc_info=True)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Doubao 请求异常: {e}",
            )
