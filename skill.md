---
name: mineru
description: "Parse PDF/DOC/PPT/Images/HTML files to Markdown using MinerU API"
version: "1.0"
author: zzx
license: MIT

category: file-processing
tags:
  - pdf
  - document
  - parsing
  - markdown
  - mineru

mcp:
  server: mineru-parser
  tools:
    - auto_parse
---

# MinerU Parser Skill

使用 MinerU API 将各种文档格式解析为 Markdown。

## 使用方法

直接输入 `/mineru` 然后提供文件路径或 URL：

```
/mineru /path/to/file.pdf
```

```
/mineru https://example.com/document.pdf
```

批量解析：

```
/mineru
- /path/to/your/report.pdf
- /path/to/your/data.docx
- https://example.com/presentation.pptx
```

## 支持的文件格式

- PDF (.pdf)
- Word (.doc, .docx)
- PowerPoint (.ppt, .pptx)
- 图片 (.png, .jpg, .jpeg, .jp2, .webp, .gif, .bmp)
- HTML (.html)

## 技术限制

- 单次最多 50 个文件
- 文件大小不超过 200MB
- 页数不超过 200 页
- 解析最长等待 10 分钟

## 输出结果

解析后的 Markdown 文件会保存在当前工作目录：

```
/path/to/file.pdf → file.md
```

## API Token

需要配置 MinerU API Token。

配置文件位置：`~/.claude/mcp-configs/mineru-parser/config.json`

获取 Token：https://mineru.net

## 如何工作

当你使用 `/mineru` 时，我会：

1. 识别你提供的文件路径或 URL
2. 调用 MCP server 的 `auto_parse` 工具
3. MinerU 会自动上传、解析、下载结果
4. 返回解析后的 Markdown 文件路径

## 错误处理

常见错误和解决方法：

| 错误 | 解决方法 |
|------|---------|
| Token 过期 | 更换新 Token |
| 文件损坏 | 检查文件完整性 |
| 文件过大 | 确保不超过 200MB |
| 页数超限 | 确保不超过 200 页 |

## 示例

解析单个 PDF：

```
/mineru /path/to/contract.pdf
```

批量解析多个文件：

```
/mineru
本地文件：
- /path/to/report.pdf
- /path/to/invoice.docx

URL文件：
- https://example.com/presentation.pptx
```

## 配置信息

- MCP Server: mineru-parser
- 配置文件: ~/.claude/mcp-configs/mineru-parser/config.json
