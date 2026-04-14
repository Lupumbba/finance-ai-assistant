"""
Ollama 本地模型实现
"""
import httpx

from config.settings import settings
from src.ai.base import AIModelBase, ChatMessage, AIResponse
from src.utils.logger import logger


class OllamaModel(AIModelBase):
    """Ollama 本地模型"""

    def __init__(self):
        self._base_url: str = settings.ollama_base_url.rstrip("/")

    @property
    def provider_name(self) -> str:
        return "ollama"

    @property
    def model_name(self) -> str:
        return settings.ollama_model

    def chat(
        self,
        messages: list[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求到 Ollama 本地服务"""
        try:
            formatted_messages = [
                {"role": msg.role, "content": msg.content} for msg in messages
            ]

            logger.debug(
                "Ollama 请求: model=%s, messages=%d, temperature=%s",
                self.model_name,
                len(formatted_messages),
                temperature,
            )

            url = f"{self._base_url}/api/chat"
            payload = {
                "model": self.model_name,
                "messages": formatted_messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            }

            with httpx.Client(timeout=120.0) as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()

            content = data.get("message", {}).get("content", "")
            usage = data.get("prompt_eval_count") or data.get("eval_count") or {}

            # 尝试提取更详细的 usage 信息
            usage_info = {}
            prompt_tokens = data.get("prompt_eval_count")
            completion_tokens = data.get("eval_count")
            if prompt_tokens is not None:
                usage_info["prompt_tokens"] = prompt_tokens
            if completion_tokens is not None:
                usage_info["completion_tokens"] = completion_tokens
            if prompt_tokens is not None and completion_tokens is not None:
                usage_info["total_tokens"] = prompt_tokens + completion_tokens

            logger.info(
                "Ollama 响应成功: model=%s, tokens=%s",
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
            logger.error("Ollama 连接失败，请确认 Ollama 服务已启动: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Ollama 连接失败，请确认服务已启动: {e}",
            )
        except httpx.TimeoutException as e:
            logger.error("Ollama 请求超时: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Ollama 请求超时: {e}",
            )
        except httpx.HTTPStatusError as e:
            logger.error("Ollama HTTP 错误: status=%d, detail=%s", e.response.status_code, e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Ollama HTTP 错误 {e.response.status_code}: {e}",
            )
        except Exception as e:
            logger.error("Ollama 请求异常: %s", e, exc_info=True)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Ollama 请求异常: {e}",
            )
