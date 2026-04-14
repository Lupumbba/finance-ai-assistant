"""
AI 模型工厂 - 根据配置返回对应的 AI 模型实例
"""
from config.settings import settings
from src.ai.base import AIModelBase
from src.utils.logger import logger


def get_ai_model() -> AIModelBase:
    """
    根据配置中的 ai_provider 返回对应的 AI 模型实例。

    支持的 provider:
        - openai
        - claude
        - deepseek
        - ollama
        - doubao

    如果 provider 未被识别或依赖缺失，默认回退到 ollama。
    """
    provider = settings.ai_provider.lower()
    logger.info("正在初始化 AI 模型, provider=%s", provider)

    # 按优先级尝试，依赖缺失时自动降级
    providers_to_try = []
    if provider == "openai":
        providers_to_try = [("openai", "src.ai.openai_model", "OpenAIModel")]
    elif provider == "claude":
        providers_to_try = [("claude", "src.ai.claude_model", "ClaudeModel")]
    elif provider == "deepseek":
        providers_to_try = [("deepseek", "src.ai.deepseek_model", "DeepSeekModel")]
    elif provider == "doubao":
        providers_to_try = [("doubao", "src.ai.doubao_model", "DoubaoModel")]
    elif provider == "ollama":
        providers_to_try = [("ollama", "src.ai.ollama_model", "OllamaModel")]

    # 如果指定的 provider 加载失败，尝试 ollama 作为后备
    if provider != "ollama":
        providers_to_try.append(("ollama", "src.ai.ollama_model", "OllamaModel"))

    for prov_name, module_path, class_name in providers_to_try:
        try:
            module = __import__(module_path, fromlist=[class_name])
            model_cls = getattr(module, class_name)
            model = model_cls()
            logger.info(
                "AI 模型已就绪: provider=%s, model=%s",
                model.provider_name,
                model.model_name,
            )
            return model
        except ImportError as e:
            logger.warning(
                "AI provider '%s' 依赖缺失 (%s)，尝试下一个...", prov_name, e
            )
        except Exception as e:
            logger.warning(
                "AI provider '%s' 初始化失败 (%s)，尝试下一个...", prov_name, e
            )

    # 最终后备：返回一个总是返回错误的模型
    logger.error("所有 AI 模型均不可用")
    return _FallbackModel()


class _FallbackModel(AIModelBase):
    """后备模型 - 当所有 AI 依赖都不可用时使用"""

    @property
    def provider_name(self) -> str:
        return "none"

    @property
    def model_name(self) -> str:
        return "fallback"

    def chat(self, messages, temperature=0.7, max_tokens=2000):
        from src.ai.base import AIResponse
        return AIResponse(
            content="",
            error="AI 模型不可用。请安装至少一个 AI SDK（openai / anthropic / httpx）并配置对应的 API Key。"
        )
