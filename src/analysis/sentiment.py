"""
FinBERT 金融新闻情感分析
"""
from typing import Optional
from dataclasses import dataclass

from src.utils.logger import logger


@dataclass
class SentimentResult:
    """情感分析结果"""
    label: str          # positive / negative / neutral
    score: float        # -1.0 到 1.0
    confidence: float   # 0.0 到 1.0


class FinBERTAnalyzer:
    """基于 FinBERT 的金融文本情感分析"""

    def __init__(self):
        self._model = None
        self._tokenizer = None
        self._loaded = False

    def _load_model(self):
        """延迟加载模型"""
        if self._loaded:
            return
        try:
            from transformers import AutoTokenizer, AutoModelForSequenceClassification
            import torch

            model_name = "ProsusAI/finbert"
            logger.info(f"正在加载 FinBERT 模型: {model_name} ...")
            self._tokenizer = AutoTokenizer.from_pretrained(model_name)
            self._model = AutoModelForSequenceClassification.from_pretrained(model_name)
            self._model.eval()
            self._loaded = True
            logger.info("FinBERT 模型加载完成")

        except ImportError:
            logger.warning(
                "transformers/torch 未安装，将使用基于规则的情感分析。"
                "安装方法: pip install transformers torch"
            )
            self._loaded = False
        except Exception as e:
            logger.error(f"FinBERT 模型加载失败: {e}")
            self._loaded = False

    def analyze(self, text: str) -> SentimentResult:
        """分析文本情感"""
        if not text or not text.strip():
            return SentimentResult(label="neutral", score=0.0, confidence=0.0)

        self._load_model()

        if self._loaded and self._model is not None:
            return self._analyze_with_model(text)
        else:
            return self._analyze_with_rules(text)

    def _analyze_with_model(self, text: str) -> SentimentResult:
        """使用 FinBERT 模型分析"""
        try:
            import torch

            inputs = self._tokenizer(
                text[:512],  # 限制长度
                return_tensors="pt",
                truncation=True,
                max_length=512,
            )

            with torch.no_grad():
                outputs = self._model(**inputs)
                probs = torch.softmax(outputs.logits, dim=-1)[0]

            # FinBERT 标签: positive (0), negative (1), neutral (2)
            labels = ["positive", "negative", "neutral"]
            scores = probs.tolist()

            best_idx = scores.index(max(scores))
            label = labels[best_idx]
            confidence = scores[best_idx]

            # 转换为 -1 到 1 的分数
            if label == "positive":
                score = confidence
            elif label == "negative":
                score = -confidence
            else:
                score = 0.0

            return SentimentResult(
                label=label,
                score=round(score, 4),
                confidence=round(confidence, 4),
            )

        except Exception as e:
            logger.error(f"FinBERT 分析失败: {e}")
            return self._analyze_with_rules(text)

    def _analyze_with_rules(self, text: str) -> SentimentResult:
        """基于规则的情感分析（备用方案）"""
        text_lower = text.lower()

        # 正面词汇
        positive_words = [
            "surge", "jump", "rise", "gain", "growth", "profit", "beat",
            "exceed", "outperform", "bullish", "upgrade", "strong",
            "record", "high", "boost", "rally", "soar", "climb",
            "上涨", "增长", "盈利", "超预期", "看涨", "强劲", "突破",
            "利好", "大涨", "新高", "提振",
        ]

        # 负面词汇
        negative_words = [
            "drop", "fall", "decline", "loss", "miss", "cut", "downgrade",
            "bearish", "weak", "low", "crash", "plunge", "slump",
            "risk", "concern", "warning", "fear", "sell-off",
            "下跌", "亏损", "不及预期", "看跌", "疲软", "暴跌",
            "利空", "风险", "担忧", "警告",
        ]

        pos_count = sum(1 for w in positive_words if w in text_lower)
        neg_count = sum(1 for w in negative_words if w in text_lower)
        total = pos_count + neg_count

        if total == 0:
            return SentimentResult(label="neutral", score=0.0, confidence=0.5)

        if pos_count > neg_count:
            score = pos_count / total
            label = "positive"
        elif neg_count > pos_count:
            score = -neg_count / total
            label = "negative"
        else:
            score = 0.0
            label = "neutral"

        confidence = total / max(len(text_lower.split()), 1)
        confidence = min(confidence, 1.0)

        return SentimentResult(
            label=label,
            score=round(score, 4),
            confidence=round(confidence, 4),
        )

    def analyze_batch(self, texts: list[str]) -> list[SentimentResult]:
        """批量分析"""
        return [self.analyze(text) for text in texts]


# 全局实例
sentiment_analyzer = FinBERTAnalyzer()
