#!/bin/bash

# MinerU Parser MCP Server 安装脚本

echo "=== MinerU Parser MCP Server 安装 ==="

# 项目目录（脚本所在目录）
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_DIR="$HOME/.claude/mcp-configs/mineru-parser"

# 检查 Python 3.10+
PYTHON_BIN=""
for py in python3.12 python3.11 python3.10 python3; do
    if command -v "$py" &> /dev/null; then
        PYTHON_BIN=$(command -v "$py")
        break
    fi
done

if [ -z "$PYTHON_BIN" ]; then
    echo "✗ 未找到 Python 3.10+，请先安装 Python"
    exit 1
fi

echo "使用 Python: $PYTHON_BIN"

# 步骤1：创建虚拟环境并安装Python依赖
echo ""
echo "步骤1: 创建虚拟环境并安装Python依赖..."
cd "$PROJECT_DIR"

if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    $PYTHON_BIN -m venv venv
    if [ $? -eq 0 ]; then
        echo "✓ 虚拟环境创建成功"
    else
        echo "✗ 虚拟环境创建失败"
        exit 1
    fi
else
    echo "✓ 虚拟环境已存在"
fi

echo "安装依赖包..."
source venv/bin/activate
pip install mcp requests

if [ $? -eq 0 ]; then
    echo "✓ Python依赖安装成功"
else
    echo "✗ Python依赖安装失败"
    exit 1
fi

# 步骤2：创建配置目录
echo ""
echo "步骤2: 创建配置文件目录..."
mkdir -p "$CONFIG_DIR"

if [ $? -eq 0 ]; then
    echo "✓ 配置目录创建成功: $CONFIG_DIR"
else
    echo "✗ 配置目录创建失败"
    exit 1
fi

# 步骤3：复制配置文件示例
echo ""
echo "步骤3: 复制配置文件示例..."
if [ ! -f "$CONFIG_DIR/config.json" ]; then
    cp "$PROJECT_DIR/config.json.example" "$CONFIG_DIR/config.json"
    echo "✓ 配置文件示例已复制"
    echo ""
    echo "⚠ 重要提示："
    echo "请编辑配置文件并填入你的MinerU API Token："
    echo "  $CONFIG_DIR/config.json"
    echo ""
    echo "获取API Token："
    echo "  1. 访问 https://mineru.net"
    echo "  2. 注册账号"
    echo "  3. 在个人中心获取API Token"
else
    echo "✓ 配置文件已存在，跳过复制"
fi

# 步骤4：验证代码
echo ""
echo "步骤4: 验证代码..."
source venv/bin/activate
python -m py_compile "$PROJECT_DIR/server.py"

if [ $? -eq 0 ]; then
    echo "✓ 代码语法验证成功"
else
    echo "✗ 代码验证失败"
    exit 1
fi

# 完成
echo ""
echo "=== 安装完成 ==="
echo ""
echo "下一步操作："
echo ""
echo "1. 编辑配置文件，填入API Token："
echo "   vim $CONFIG_DIR/config.json"
echo ""
echo "2. MCP 服务器配置在项目目录的 .mcp.json 中"
echo "   Claude Code 会自动识别项目目录下的 .mcp.json 文件"
echo ""
echo "3. 重启Claude Code加载MCP服务器"
echo ""
echo "4. 在Claude Code中测试："
echo "   请帮我解析这个PDF文件：/path/to/your/file.pdf"
echo ""
echo "详细文档请查看："
echo "  $PROJECT_DIR/README.md"
echo ""
