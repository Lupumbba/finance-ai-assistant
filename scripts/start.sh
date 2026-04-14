# Finance AI Assistant - 启动脚本
#!/bin/bash

echo "🤖 Finance AI Assistant - 启动脚本"
echo "=================================="

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件，正在从模板创建..."
    cp .env.example .env
    echo "✅ 已创建 .env 文件，请编辑填入您的 API Key"
    echo "   nano .env"
    exit 1
fi

# 检查 Python 版本
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "📦 Python 版本: $python_version"

# 检查虚拟环境
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "⚠️  建议在虚拟环境中运行"
    echo "   python3 -m venv venv"
    echo "   source venv/bin/activate"
fi

# 检查依赖
echo "📦 检查依赖..."
pip install -r requirements.txt --break-system-packages -q 2>/dev/null

echo ""
echo "请选择启动模式:"
echo "  1) 📊 Web 界面 (Streamlit)"
echo "  2) 🔌 API 服务 (FastAPI)"
echo "  3) 💬 CLI 问答"
echo "  4) 📰 CLI 每日简报"
echo ""
read -p "请输入选项 (1-4): " choice

case $choice in
    1)
        echo "🚀 启动 Web 界面..."
        streamlit run src/web/app.py --server.port=8501
        ;;
    2)
        echo "🚀 启动 API 服务..."
        uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
        ;;
    3)
        echo "🚀 启动 CLI 问答..."
        python -m src.cli.main ask -i
        ;;
    4)
        echo "🚀 生成每日简报..."
        python -m src.cli.main daily --save
        ;;
    *)
        echo "❌ 无效选项"
        ;;
esac
