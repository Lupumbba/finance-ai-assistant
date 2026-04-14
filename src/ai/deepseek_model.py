"""
DeepSeek 模型实现（OpenAI 兼容接口）
"""
from typing import Optional

import openai

from config.settings import settings
from src.ai.base import AIModelBase, ChatMessage, AIResponse
from src.utils.logger import logger


class DeepSeekModel(AIModelBase):
    """DeepSeek 模型（使用 OpenAI 兼容接口）"""

    def __init__(self):
        self._client: Optional[openai.OpenAI] = None

    def _get_client(self) -> openai.OpenAI:
        """懒加载 DeepSeek 客户端"""
        if self._client is None:
            self._client = openai.OpenAI(
                api_key=settings.deepseek_api_key,
                base_url=settings.deepseek_base_url,
            )
            logger.info(
                "DeepSeek 客户端已初始化, base_url=%s",
                settings.deepseek_base_url,
            )
        return self._client

    @property
    def provider_name(self) -> str:
        return "deepseek"

    @property
    def model_name(self) -> str:
        return settings.deepseek_model

    def chat(
        self,
        messages: list[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求到 DeepSeek"""
        try:
            client = self._get_client()
            formatted_messages = [
                {"role": msg.role, "content": msg.content} for msg in messages
            ]

            logger.debug(
                "DeepSeek 请求: model=%s, messages=%d, temperature=%s",
                self.model_name,
                len(formatted_messages),
                temperature,
            )

            response = client.chat.completions.create(
                model=self.model_name,
                messages=formatted_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            content = response.choices[0].message.content or ""
            usage = {}
            if response.usage:
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                }

            logger.info(
                "DeepSeek 响应成功: model=%s, tokens=%s",
                self.model_name,
                usage.get("total_tokens", "N/A"),
            )

            return AIResponse(
                content=content,
                model=self.model_name,
                provider=self.provider_name,
                usage=usage,
            )

        except openai.AuthenticationError as e:
            logger.error("DeepSeek 认证失败: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"DeepSeek 认证失败: {e}",
            )
        except openai.RateLimitError as e:
            logger.error("DeepSeek 请求频率超限: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"DeepSeek 请求频率超限: {e}",
            )
        except openai.APIConnectionError as e:
            logger.error("DeepSeek 连接失败: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"DeepSeek 连接失败: {e}",
            )
        except Exception as e:
            logger.error("DeepSeek 请求异常: %s", e, exc_info=True)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"DeepSeek 请求异常: {e}",
            )
