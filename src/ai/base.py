"""
AI 模型统一接口（抽象基类）
"""
from abc import ABC, abstractmethod
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class ChatMessage:
    """聊天消息"""
    role: str  # system / user / assistant
    content: str


@dataclass
class AIResponse:
    """AI 响应"""
    content: str
    model: str = ""
    provider: str = ""
    usage: dict = field(default_factory=dict)
    error: Optional[str] = None


class AIModelBase(ABC):
    """AI 模型抽象基类"""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """提供商名称"""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """模型名称"""
        pass

    @abstractmethod
    def chat(
        self,
        messages: list[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> AIResponse:
        """发送聊天请求"""
        pass

    def analyze_stock(
        self,
        question: str,
        stock_data: dict,
        news_summary: str,
        technical_data: dict = None,
    ) -> AIResponse:
        """分析股票（便捷方法）"""
        system_prompt = """你是一个专业的金融分析师 AI 助手。你的任务是：
1. 根据提供的股票行情数据、技术指标和市场新闻，回答用户的投资问题
2. 给出客观、有数据支撑的分析
3. 明确标注风险提示
4. 使用中文回答

请基于以下数据进行分析：
- 股票行情数据
- 技术指标（RSI、MACD、布林带等）
- 相关市场新闻和情感分析

注意：你的分析仅供参考，不构成投资建议。"""

        user_content = f"""用户问题：{question}

## 股票行情数据
{stock_data}

## 市场新闻摘要
{news_summary}
"""
        if technical_data:
            user_content += f"\n## 技术指标\n{technical_data}\n"

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_content),
        ]

        return self.chat(messages, temperature=0.3)

    def generate_daily_advice(
        self,
        market_overview: dict,
        stock_reports: list[dict],
        top_news: str,
    ) -> AIResponse:
        """生成每日投资建议"""
        system_prompt = """你是一个专业的金融分析师。请根据今日市场数据生成每日投资简报。

要求：
1. 总结今日市场整体表现
2. 对重点关注股票给出简要分析
3. 给出 3-5 条关键投资建议
4. 提醒主要风险因素
5. 使用中文，格式清晰
6. 语气专业但易懂"""

        user_content = f"""## 今日市场数据

### 市场概览
{market_overview}

### 个股数据
{stock_reports}

### 今日重点新闻
{top_news}

请生成今日投资简报。"""

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_content),
        ]

        return self.chat(messages, temperature=0.5, max_tokens=3000)
