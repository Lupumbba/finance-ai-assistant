"""
技术指标计算 - RSI, MACD, 布林带等
"""
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class TechnicalIndicators:
    """技术指标集合"""
    symbol: str
    rsi: float = 0.0              # RSI (0-100)
    macd_line: float = 0.0        # MACD 线
    macd_signal: float = 0.0      # MACD 信号线
    macd_histogram: float = 0.0   # MACD 柱状图
    bollinger_upper: float = 0.0  # 布林带上轨
    bollinger_middle: float = 0.0 # 布林带中轨
    bollinger_lower: float = 0.0  # 布林带下轨
    sma_20: float = 0.0           # 20日均线
    sma_50: float = 0.0           # 50日均线
    sma_200: float = 0.0          # 200日均线
    ema_12: float = 0.0           # 12日指数均线
    ema_26: float = 0.0           # 26日指数均线
    volume_avg: float = 0.0       # 平均成交量
    signal: str = "neutral"       # 综合信号: bullish / bearish / neutral

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "rsi": self.rsi,
            "macd_line": self.macd_line,
            "macd_signal": self.macd_signal,
            "macd_histogram": self.macd_histogram,
            "bollinger_upper": self.bollinger_upper,
            "bollinger_middle": self.bollinger_middle,
            "bollinger_lower": self.bollinger_lower,
            "sma_20": self.sma_20,
            "sma_50": self.sma_50,
            "sma_200": self.sma_200,
            "ema_12": self.ema_12,
            "ema_26": self.ema_26,
            "volume_avg": self.volume_avg,
            "signal": self.signal,
        }


class TechnicalAnalyzer:
    """技术指标计算器"""

    @staticmethod
    def calculate(closes: list[float], volumes: list[float] = None) -> TechnicalIndicators:
        """从收盘价计算所有技术指标"""
        if len(closes) < 2:
            return TechnicalIndicators(symbol="")

        indicators = TechnicalIndicators(symbol="")

        # SMA
        indicators.sma_20 = TechnicalAnalyzer._sma(closes, 20)
        indicators.sma_50 = TechnicalAnalyzer._sma(closes, 50)
        indicators.sma_200 = TechnicalAnalyzer._sma(closes, 200)

        # EMA
        indicators.ema_12 = TechnicalAnalyzer._ema(closes, 12)
        indicators.ema_26 = TechnicalAnalyzer._ema(closes, 26)

        # RSI
        indicators.rsi = TechnicalAnalyzer._rsi(closes, 14)

        # MACD
        macd_line, signal_line, histogram = TechnicalAnalyzer._macd(closes)
        indicators.macd_line = macd_line
        indicators.macd_signal = signal_line
        indicators.macd_histogram = histogram

        # Bollinger Bands
        upper, middle, lower = TechnicalAnalyzer._bollinger(closes, 20)
        indicators.bollinger_upper = upper
        indicators.bollinger_middle = middle
        indicators.bollinger_lower = lower

        # Volume Average
        if volumes and len(volumes) > 0:
            indicators.volume_avg = sum(volumes[-20:]) / min(len(volumes), 20)

        # 综合信号
        indicators.signal = TechnicalAnalyzer._generate_signal(indicators)

        return indicators

    @staticmethod
    def _sma(data: list[float], period: int) -> float:
        """简单移动平均"""
        if len(data) < period:
            return sum(data) / len(data) if data else 0
        return sum(data[-period:]) / period

    @staticmethod
    def _ema(data: list[float], period: int) -> float:
        """指数移动平均"""
        if len(data) < period:
            return sum(data) / len(data) if data else 0

        multiplier = 2 / (period + 1)
        ema = sum(data[:period]) / period
        for price in data[period:]:
            ema = (price - ema) * multiplier + ema
        return ema

    @staticmethod
    def _rsi(data: list[float], period: int = 14) -> float:
        """相对强弱指数"""
        if len(data) < period + 1:
            return 50.0  # 默认中性

        deltas = [data[i] - data[i-1] for i in range(1, len(data))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]

        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period

        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period

        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return round(100 - (100 / (1 + rs)), 2)

    @staticmethod
    def _macd(data: list[float], fast: int = 12, slow: int = 26, signal: int = 9) -> tuple:
        """MACD 指标"""
        if len(data) < slow + signal:
            return 0.0, 0.0, 0.0

        ema_fast = TechnicalAnalyzer._ema(data, fast)
        ema_slow = TechnicalAnalyzer._ema(data, slow)
        macd_line = ema_fast - ema_slow

        # 简化的信号线计算
        if len(data) >= slow + signal:
            signal_line = TechnicalAnalyzer._ema(data[signal:], slow)
            signal_line = TechnicalAnalyzer._ema(data, slow) - TechnicalAnalyzer._ema(
                [data[0]] * signal + data, slow
            )
        else:
            signal_line = macd_line

        histogram = macd_line - signal_line
        return round(macd_line, 4), round(signal_line, 4), round(histogram, 4)

    @staticmethod
    def _bollinger(data: list[float], period: int = 20, std_dev: float = 2.0) -> tuple:
        """布林带"""
        if len(data) < period:
            middle = sum(data) / len(data) if data else 0
            return middle, middle, middle

        recent = data[-period:]
        middle = sum(recent) / period
        variance = sum((x - middle) ** 2 for x in recent) / period
        std = variance ** 0.5

        upper = middle + std_dev * std
        lower = middle - std_dev * std
        return round(upper, 4), round(middle, 4), round(lower, 4)

    @staticmethod
    def _generate_signal(indicators: TechnicalIndicators) -> str:
        """生成综合技术信号"""
        score = 0

        # RSI 信号
        if indicators.rsi < 30:
            score += 2  # 超卖，看涨
        elif indicators.rsi > 70:
            score -= 2  # 超买，看跌
        elif indicators.rsi < 45:
            score += 1
        elif indicators.rsi > 55:
            score -= 1

        # MACD 信号
        if indicators.macd_histogram > 0:
            score += 1
        else:
            score -= 1

        # 均线信号
        if indicators.sma_20 > indicators.sma_50:
            score += 1  # 短期在长期上方，看涨
        else:
            score -= 1

        # 布林带信号
        if indicators.bollinger_middle > 0:
            price_position = 0  # 需要当前价格
            # 简化：使用最后收盘价相对布林带位置
            if indicators.bollinger_lower > 0:
                bb_range = indicators.bollinger_upper - indicators.bollinger_lower
                if bb_range > 0:
                    # 如果接近下轨，看涨；接近上轨，看跌
                    pass  # 需要当前价格，这里简化处理

        if score >= 2:
            return "bullish"
        elif score <= -2:
            return "bearish"
        else:
            return "neutral"
