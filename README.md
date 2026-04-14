# AI 财经新闻助手

一个基于 Python 的 AI 驱动财经新闻助手，提供每日投资简报、实时行情监控和智能问答功能。

## ✨ 功能特性

- 📊 **每日投资简报** — 30+ 只美国明星股票的行情、新闻和 AI 投资建议
- 💬 **AI 智能问答** — 结合实时行情和市场新闻，回答您的投资问题
- 📰 **多源新闻聚合** — 整合 Finnhub、CNBC、Reuters、WSJ、Bloomberg 等 8+ 权威媒体
- 📈 **技术分析** — RSI、MACD、布林带等技术指标自动计算
- 🧠 **情感分析** — 基于 FinBERT 的金融新闻情感评分
- 🔄 **实时监控** — WebSocket 实时行情推送
- 🌐 **双模式交互** — CLI 命令行 + Streamlit Web 界面
- 🤖 **多模型支持** — OpenAI / Claude / DeepSeek / 豆包 / Ollama 自由切换
- 🐳 **Docker 部署** — 一键容器化部署

## 🏗️ 系统架构

```
用户界面层:  CLI (Rich) + Web (Streamlit)
     ↕
后端 API:   FastAPI REST API
     ↕
AI 引擎层:  OpenAI / Claude / DeepSeek / 豆包 / Ollama (可插拔)
     ↕
数据处理层:  新闻聚合 + FinBERT 情感分析 + 技术指标
     ↕
数据采集层:  Finnhub + yfinance + RSS (8+媒体) + Alpha Vantage
     ↕
数据存储层:  SQLite 缓存 + 文件系统
```

## 🚀 快速开始

### 方式 1: 本地安装

```bash
# 克隆仓库
git clone https://github.com/YOUR_USERNAME/finance-ai-assistant.git
cd finance-ai-assistant

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 API Key

# 启动 CLI
python -m src.cli.main daily     # 每日简报
python -m src.cli.main ask       # AI 问答

# 启动 Web 界面
streamlit run src/web/app.py
```

### 方式 2: Docker 部署

```bash
# 构建并启动
docker-compose up --build

# 访问 Web 界面
# http://localhost:8501
```

## ⚙️ 配置说明

复制 `.env.example` 为 `.env` 并填入以下配置：

### 必需配置

| 配置项 | 说明 | 获取方式 |
|--------|------|----------|
| `FINNHUB_API_KEY` | Finnhub API Key | [finnhub.io](https://finnhub.io/) 免费注册 |

### 可选配置（AI 模型，至少配置一个）

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `AI_PROVIDER` | AI 模型提供商 | `openai` |
| `OPENAI_API_KEY` | OpenAI API Key | — |
| `OPENAI_MODEL` | OpenAI 模型 | `gpt-4o-mini` |
| `CLAUDE_API_KEY` | Anthropic API Key | — |
| `CLAUDE_MODEL` | Claude 模型 | `claude-3-haiku-20240307` |
| `DEEPSEEK_API_KEY` | DeepSeek API Key | — |
| `DEEPSEEK_MODEL` | DeepSeek 模型 | `deepseek-chat` |
| `DOUBAO_API_KEY` | 豆包 API Key | — |
| `DOUBAO_MODEL` | 豆包模型 | `doubao-pro-32k` |

### 完全免费方案

不配置任何 AI API Key 时，系统会使用 Ollama 本地模型（需提前安装 [Ollama](https://ollama.ai/)）：

```bash
# 安装 Ollama 后拉取模型
ollama pull qwen2.5:7b
```

## 📋 CLI 命令

```bash
# 每日投资简报
python -m src.cli.main daily

# AI 问答
python -m src.cli.main ask "英伟达最近怎么样？"

# 实时监控（每60秒刷新）
python -m src.cli.main watch --interval 60

# 股票池管理
python -m src.cli.main portfolio list
python -m src.cli.main portfolio add COIN
python -m src.cli.main portfolio remove TSLA
```

## 📊 关注股票池

| 板块 | 股票 |
|------|------|
| 🔵 科技巨头 | AAPL, MSFT, NVDA, GOOGL, AMZN, META, TSLA, AVGO, CRM, AMD, NFLX, ORCL |
| 🟢 金融蓝筹 | JPM, GS, BAC, V, MA, MS, BLK, AXP |
| 🟡 消费品牌 | KO, PEP, COST, WMT, MCD |
| 🔴 医疗健康 | UNH, JNJ, PFE, LLY, ABBV |
| 🟣 能源工业 | XOM, CVX, CAT, BA |
| ⭐ 其他明星 | DIS, UBER, SQ |

## 🛠️ 技术栈

- **后端**: Python 3.10+, FastAPI
- **前端**: Streamlit, Rich
- **数据源**: Finnhub, yfinance, Alpha Vantage, RSS Feeds
- **AI**: OpenAI, Anthropic, DeepSeek, 豆包, Ollama
- **NLP**: FinBERT (HuggingFace Transformers)
- **数据**: pandas, numpy, SQLite
- **部署**: Docker, docker-compose

## 📄 License

MIT License

## ⚠️ 免责声明

本工具仅供学习和研究用途，不构成任何投资建议。投资有风险，决策需谨慎。
