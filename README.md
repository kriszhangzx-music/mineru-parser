# MinerU Parser MCP Server

MinerU文件解析API的MCP服务器，提供自动化端到端文件解析服务。

## 功能特性

- ✅ **全格式支持**：PDF、DOC、DOCX、PPT、PPTX、图片（PNG/JPG/JPEG/JP2/WebP/GIF/BMP）、HTML
- ✅ **自动化流程**：自动上传、自动轮询、自动下载、自动清理
- ✅ **批量处理**：支持批量文件解析（最多50个）
- ✅ **双模式支持**：本地文件上传 + URL提交
- ✅ **智能识别**：自动识别文件类型，HTML文件自动切换模型
- ✅ **只输出Markdown**：简化输出，只保留最终markdown文件
- ✅ **友好错误处理**：错误码 + 中文解决建议

## 安装

### 1. 安装依赖

**前提条件**：需要 Python 3.10 或更高版本

```bash
# 安装依赖
pip install mcp requests
```

#### 使用安装脚本

```bash
bash install.sh
```

### 2. 配置API Token

创建配置文件目录：

```bash
mkdir -p ~/.claude/mcp-configs/mineru-parser
```

复制配置文件示例：

```bash
cp config.json.example ~/.claude/mcp-configs/mineru-parser/config.json
```

编辑配置文件，填入你的MinerU API Token：

```json
{
  "api_token": "your-real-api-token-here",
  "api_base_url": "https://mineru.net/api/v4",
  "poll_interval_seconds": 5,
  "max_poll_attempts": 120
}
```

**获取API Token：**
1. 访问 [MinerU官网](https://mineru.net)
2. 注册账号
3. 在个人中心获取API Token

### 3. 配置MCP服务器

MCP服务器通过项目目录下的 `.mcp.json` 文件配置：

```json
{
  "mcpServers": {
    "mineru-parser": {
      "command": "venv/bin/python",
      "args": ["server.py"],
      "cwd": "."
    }
  }
}
```

Claude Code会自动识别项目目录下的`.mcp.json`文件。首次使用时可能需要批准MCP服务器。

### 4. 重启Claude Code

重启Claude Code以加载MCP服务器。

## 使用方法

### 在Claude Code中使用

#### 解析本地文件

```
请帮我解析这些PDF文件：
- /path/to/your/document.pdf
- /path/to/your/data.pdf
```

Claude会自动调用`auto_parse`工具，传入文件路径列表。

#### 解析URL文件

```
请帮我解析这个URL文件：https://example.com/document.pdf
```

Claude会自动调用`auto_parse`工具，传入URL列表。

#### 批量解析

```
请帮我批量解析以下文件：
本地文件：
- /path/to/your/document.pdf
- /path/to/your/data.docx

URL文件：
- https://example.com/presentation.pptx
```

### 工具参数

**auto_parse工具参数：**

```json
{
  "files": ["路径1", "路径2"],  // 本地文件路径列表（可选）
  "urls": ["URL1", "URL2"]      // 文件URL列表（可选）
}
```

**说明：**
- `files`和`urls`至少提供一个
- 单次最多50个文件
- 支持混合提交（本地文件 + URL）

## 输出结果

### 成功示例

```json
{
  "success": true,
  "results": [
    {
      "original_file": "report.pdf",
      "markdown_path": "/path/to/output/report.md",
      "status": "done"
    },
    {
      "original_file": "data.docx",
      "markdown_path": "/path/to/output/data.md",
      "status": "done"
    }
  ],
  "errors": []
}
```

### 失败示例

```json
{
  "success": false,
  "results": [
    {
      "original_file": "report.pdf",
      "markdown_path": "/path/to/output/report.md",
      "status": "done"
    }
  ],
  "errors": [
    {
      "original_file": "bad.pdf",
      "error_code": "-60003",
      "error_message": "文件读取失败",
      "solution": "检查文件是否损坏"
    }
  ]
}
```

## 工作流程

1. **用户输入**：提供文件路径或URL
2. **自动识别**：根据扩展名识别文件类型
3. **批量上传**：调用MinerU API上传文件或提交URL
4. **自动轮询**：每5秒查询一次任务状态，最长等待10分钟
5. **下载结果**：下载ZIP文件，提取markdown
6. **自动清理**：删除临时ZIP文件，只保留markdown
7. **返回结果**：输出markdown文件路径列表

## 支持的文件格式

| 格式 | 扩展名 | 模型版本 |
|------|--------|----------|
| PDF | .pdf | pipeline |
| Word | .doc, .docx | pipeline |
| PowerPoint | .ppt, .pptx | pipeline |
| 图片 | .png, .jpg, .jpeg, .jp2, .webp, .gif, .bmp | pipeline |
| HTML | .html | MinerU-HTML |

## 错误处理

服务器会自动处理常见错误，并提供中文解决建议：

| 错误码 | 原因 | 解决建议 |
|--------|------|----------|
| A0202 | Token错误 | 检查Token格式，添加Bearer前缀 |
| A0211 | Token过期 | 更换新Token |
| -60003 | 文件读取失败 | 检查文件是否损坏 |
| -60005 | 文件大小超限 | 文件大小不超过200MB |
| -60006 | 页数超限 | 页数不超过200页 |
| -60018 | 每日任务数上限 | 明日再来 |

更多错误码详见源代码中的`ERROR_CODE_MAP`。

## 技术限制

- 单次最多50个文件
- 文件大小不超过200MB
- 页数不超过200页
- 上传链接有效期24小时
- 轮询最长等待10分钟

## 配置参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| api_token | MinerU API Token | 必填 |
| api_base_url | API基础URL | https://mineru.net/api/v4 |
| poll_interval_seconds | 轮询间隔（秒） | 5 |
| max_poll_attempts | 最大轮询次数 | 120 |

## 项目结构

```
mineru-parser/
├── server.py              # MCP服务器主程序
├── config.json.example    # 配置文件示例
├── requirements.txt       # Python依赖
├── skill.md               # Claude Code 技能定义
└── README.md              # 使用文档
```

## Claude Code Skill

本项目同时包含一个 Claude Code Skill 定义文件 `skill.md`，可以通过以下方式安装：

1. 将 `skill.md` 复制到 `~/.claude/skills/mineru/skill.md`
2. 重启 Claude Code
3. 使用 `/mineru` 命令调用

## 开发信息

- **Python版本**：3.10+
- **依赖库**：mcp, requests
- **API文档**：基于MinerU API v4

## 许可证

MIT License

## 支持

如有问题，请：
1. 查看本文档
2. 检查配置文件
3. 查看[MinerU官方文档](https://mineru.net)
4. 在Claude Code中询问
