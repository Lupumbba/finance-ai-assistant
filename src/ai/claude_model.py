"""
Claude (Anthropic) 模型实现
"""
from typing import Optional

import anthropic

from config.settings import settings
from src.ai.base import AIModelBase, ChatMessage, AIResponse
from src.utils.logger import logger


class ClaudeModel(AIModelBase):
    """Claude (Anthropic) 模型"""

    def __init__(self):
        self._client: Optional[anthropic.Anthropic] = None

    def _get_client(self) -> anthropic.Anthropic:
        """懒加载 Anthropic 客户端"""
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=settings.claude_api_key)
            logger.info("Anthropic 客户端已初始化")
        return self._client

    @property
    def provider_name(self) -> str:
        return "claude"

    @property
    def model_name(self) -> str:
        return settings.claude_model

    def chat(
        self,
        messages: list[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求到 Anthropic Claude"""
        try:
            client = self._get_client()

            # 分离 system 消息和其他消息
            system_content = ""
            chat_messages = []
            for msg in messages:
                if msg.role == "system":
                    system_content = msg.content
                else:
                    chat_messages.append({
                        "role": msg.role,
                        "content": msg.content,
                    })

            logger.debug(
                "Claude 请求: model=%s, messages=%d, temperature=%s",
                self.model_name,
                len(chat_messages),
                temperature,
            )

            kwargs = {
                "model": self.model_name,
                "messages": chat_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            if system_content:
                kwargs["system"] = system_content

            response = client.messages.create(**kwargs)

            # 提取文本内容
            content = ""
            for block in response.content:
                if block.type == "text":
                    content += block.text

            usage = {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            }

            logger.info(
                "Claude 响应成功: model=%s, input_tokens=%d, output_tokens=%d",
                self.model_name,
                usage.get("input_tokens", 0),
                usage.get("output_tokens", 0),
            )

            return AIResponse(
                content=content,
                model=self.model_name,
                provider=self.provider_name,
                usage=usage,
            )

        except anthropic.AuthenticationError as e:
            logger.error("Claude 认证失败: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Claude 认证失败: {e}",
            )
        except anthropic.RateLimitError as e:
            logger.error("Claude 请求频率超限: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Claude 请求频率超限: {e}",
            )
        except anthropic.APIConnectionError as e:
            logger.error("Claude 连接失败: %s", e)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Claude 连接失败: {e}",
            )
        except Exception as e:
            logger.error("Claude 请求异常: %s", e, exc_info=True)
            return AIResponse(
                content="",
                model=self.model_name,
                provider=self.provider_name,
                error=f"Claude 请求异常: {e}",
            )
