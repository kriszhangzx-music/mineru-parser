#!/usr/bin/env python3
"""
MinerU Parser MCP Server
提供自动化的MinerU文件解析服务
"""

import json
import os
import time
import zipfile
import tempfile
import shutil
from pathlib import Path
from typing import Any, Optional
import requests

# MCP SDK
from mcp.server.models import InitializationOptions
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ServerCapabilities, ToolsCapability

# 配置文件路径
CONFIG_FILE = Path.home() / ".claude" / "mcp-configs" / "mineru-parser" / "config.json"

# API基础URL
API_BASE_URL = "https://mineru.net/api/v4"

# 错误码映射表（中文建议）
ERROR_CODE_MAP = {
    "A0202": {"message": "Token错误", "solution": "检查Token格式，添加Bearer前缀或更换Token"},
    "A0211": {"message": "Token过期", "solution": "更换新Token"},
    "-500": {"message": "传参错误", "solution": "确保参数类型和Content-Type正确"},
    "-10001": {"message": "服务异常", "solution": "稍后再试"},
    "-10002": {"message": "请求参数错误", "solution": "检查请求参数格式"},
    "-60001": {"message": "生成上传URL失败", "solution": "稍后再试"},
    "-60002": {"message": "获取文件格式失败", "solution": "确保文件名带正确后缀"},
    "-60003": {"message": "文件读取失败", "solution": "检查文件是否损坏"},
    "-60004": {"message": "空文件", "solution": "上传有效文件"},
    "-60005": {"message": "文件大小超限", "solution": "最大200MB"},
    "-60006": {"message": "页数超限", "solution": "拆分文件"},
    "-60007": {"message": "模型服务不可用", "solution": "稍后重试或联系支持"},
    "-60008": {"message": "文件读取超时", "solution": "检查URL可访问性"},
    "-60009": {"message": "任务队列满", "solution": "稍后再试"},
    "-60010": {"message": "解析失败", "solution": "稍后再试"},
    "-60011": {"message": "获取有效文件失败", "solution": "确保文件已上传"},
    "-60012": {"message": "找不到任务", "solution": "确保task_id有效且未删除"},
    "-60013": {"message": "无权限访问", "solution": "只能访问自己的任务"},
    "-60014": {"message": "删除运行中任务", "solution": "运行中任务不支持删除"},
    "-60015": {"message": "文件转换失败", "solution": "手动转为PDF再上传"},
    "-60016": {"message": "指定格式转换失败", "solution": "尝试其他格式或重试"},
    "-60017": {"message": "重试次数上限", "solution": "等模型升级后重试"},
    "-60018": {"message": "每日任务数上限", "solution": "明日再来"},
    "-60019": {"message": "HTML解析额度不足", "solution": "明日再来"},
    "-60020": {"message": "文件拆分失败", "solution": "稍后重试"},
    "-60021": {"message": "读取页数失败", "solution": "稍后重试"},
    "-60022": {"message": "网页读取失败", "solution": "网络问题或限频，稍后重试"},
}

# 支持的文件格式
SUPPORTED_FORMATS = {
    "pdf": "pipeline",
    "doc": "pipeline",
    "docx": "pipeline",
    "ppt": "pipeline",
    "pptx": "pipeline",
    "png": "pipeline",
    "jpg": "pipeline",
    "jpeg": "pipeline",
    "jp2": "pipeline",
    "webp": "pipeline",
    "gif": "pipeline",
    "bmp": "pipeline",
    "html": "MinerU-HTML",
}

# 创建MCP服务器实例
server = Server("mineru-parser")


def load_config() -> dict:
    """加载配置文件"""
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"配置文件不存在: {CONFIG_FILE}\n"
            f"请创建配置文件并设置api_token"
        )

    with open(CONFIG_FILE, 'r') as f:
        config = json.load(f)

    if "api_token" not in config:
        raise ValueError("配置文件缺少api_token字段")

    return config


def get_file_extension(filename: str) -> str:
    """获取文件扩展名"""
    return Path(filename).suffix.lstrip('.').lower()


def determine_model_version(filename: str) -> str:
    """根据文件类型确定model_version"""
    ext = get_file_extension(filename)

    if ext not in SUPPORTED_FORMATS:
        raise ValueError(f"不支持的文件格式: {ext}")

    return SUPPORTED_FORMATS[ext]


def upload_local_files(files: list[str], token: str) -> tuple[str, list[str]]:
    """
    上传本地文件到MinerU

    Args:
        files: 本地文件路径列表
        token: API Token

    Returns:
        batch_id: 批量任务ID
        uploaded_files: 成功上传的文件名列表
    """
    # 准备文件信息
    file_infos = []
    for file_path in files:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        file_infos.append({
            "name": path.name,
            "data_id": path.stem
        })

    # 调用API获取上传URL
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }

    # 根据第一个文件确定model_version（批量上传时所有文件应该是同一类型）
    model_version = determine_model_version(file_infos[0]["name"])

    data = {
        "files": file_infos,
        "model_version": model_version
    }

    response = requests.post(
        f"{API_BASE_URL}/file-urls/batch",
        headers=headers,
        json=data
    )

    if response.status_code != 200:
        raise RuntimeError(f"API请求失败: {response.status_code}")

    result = response.json()

    if result["code"] != 0:
        error_code = str(result.get("code", "unknown"))
        error_info = ERROR_CODE_MAP.get(error_code, {
            "message": result.get("msg", "未知错误"),
            "solution": "请查看API文档或联系支持"
        })
        raise RuntimeError(
            f"申请上传URL失败 (错误码: {error_code}): {error_info['message']}\n"
            f"解决建议: {error_info['solution']}"
        )

    batch_id = result["data"]["batch_id"]
    upload_urls = result["data"]["file_urls"]

    # 上传文件
    uploaded_files = []
    for i, file_path in enumerate(files):
        url = upload_urls[i]
        with open(file_path, 'rb') as f:
            upload_response = requests.put(url, data=f)

            if upload_response.status_code == 200:
                uploaded_files.append(Path(file_path).name)
            else:
                print(f"文件上传失败: {file_path}")

    return batch_id, uploaded_files


def submit_urls(urls: list[str], token: str) -> str:
    """
    提交URL文件进行解析

    Args:
        urls: 文件URL列表
        token: API Token

    Returns:
        batch_id: 批量任务ID
    """
    # 准备文件信息
    file_infos = []
    for url in urls:
        # 从URL提取文件名
        filename = url.split('/')[-1] or "document"
        file_infos.append({
            "url": url,
            "data_id": filename.split('.')[0]
        })

    # 调用API提交任务
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }

    # 根据第一个URL确定model_version
    model_version = determine_model_version(file_infos[0]["url"].split('/')[-1])

    data = {
        "files": file_infos,
        "model_version": model_version
    }

    response = requests.post(
        f"{API_BASE_URL}/extract/task/batch",
        headers=headers,
        json=data
    )

    if response.status_code != 200:
        raise RuntimeError(f"API请求失败: {response.status_code}")

    result = response.json()

    if result["code"] != 0:
        error_code = str(result.get("code", "unknown"))
        error_info = ERROR_CODE_MAP.get(error_code, {
            "message": result.get("msg", "未知错误"),
            "solution": "请查看API文档或联系支持"
        })
        raise RuntimeError(
            f"提交任务失败 (错误码: {error_code}): {error_info['message']}\n"
            f"解决建议: {error_info['solution']}"
        )

    return result["data"]["batch_id"]


def poll_results(batch_id: str, token: str,
                 poll_interval: int = 5,
                 max_attempts: int = 120) -> dict:
    """
    自动轮询任务结果

    Args:
        batch_id: 批量任务ID
        token: API Token
        poll_interval: 轮询间隔（秒）
        max_attempts: 最大轮询次数

    Returns:
        结果数据
    """
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }

    for attempt in range(max_attempts):
        response = requests.get(
            f"{API_BASE_URL}/extract-results/batch/{batch_id}",
            headers=headers
        )

        if response.status_code != 200:
            raise RuntimeError(f"查询失败: {response.status_code}")

        result = response.json()

        if result["code"] != 0:
            error_code = str(result.get("code", "unknown"))
            error_info = ERROR_CODE_MAP.get(error_code, {
                "message": result.get("msg", "未知错误"),
                "solution": "请查看API文档或联系支持"
            })
            raise RuntimeError(
                f"查询结果失败 (错误码: {error_code}): {error_info['message']}\n"
                f"解决建议: {error_info['solution']}"
            )

        extract_results = result["data"]["extract_result"]

        # 检查所有任务是否完成
        all_done = all(
            item["state"] in ["done", "failed"]
            for item in extract_results
        )

        if all_done:
            return result["data"]

        # 未完成，继续轮询
        time.sleep(poll_interval)

    # 超时
    raise RuntimeError(
        f"轮询超时（{max_attempts * poll_interval}秒）\n"
        f"部分任务仍在运行，请稍后手动查询"
    )


def download_and_extract_markdown(zip_url: str,
                                   original_filename: str,
                                   output_dir: Path) -> Path:
    """
    下载ZIP并提取markdown文件

    Args:
        zip_url: ZIP下载URL
        original_filename: 原始文件名
        output_dir: 输出目录

    Returns:
        markdown文件路径
    """
    # 创建临时目录
    temp_dir = tempfile.mkdtemp()

    try:
        # 下载ZIP
        zip_path = Path(temp_dir) / "result.zip"
        response = requests.get(zip_url)

        if response.status_code != 200:
            raise RuntimeError(f"下载ZIP失败: {response.status_code}")

        with open(zip_path, 'wb') as f:
            f.write(response.content)

        # 解压ZIP
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(temp_dir)

        # 查找full.md文件
        md_file = None
        for file in Path(temp_dir).rglob("full.md"):
            md_file = file
            break

        if not md_file:
            raise RuntimeError("ZIP中未找到full.md文件")

        # 重命名并移动到输出目录
        output_filename = Path(original_filename).stem + ".md"
        output_path = output_dir / output_filename
        shutil.move(str(md_file), str(output_path))

        return output_path

    finally:
        # 清理临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)


@server.list_tools()
async def list_tools() -> list[Tool]:
    """列出可用工具"""
    return [
        Tool(
            name="auto_parse",
            description="自动解析本地文件或URL文件，返回markdown格式结果。支持PDF、DOC、PPT、图片、HTML等格式。",
            inputSchema={
                "type": "object",
                "properties": {
                    "files": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "本地文件路径列表（可选）"
                    },
                    "urls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "文件URL列表（可选）"
                    }
                },
                "required": []
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """执行工具"""
    if name != "auto_parse":
        raise ValueError(f"未知工具: {name}")

    files = arguments.get("files", [])
    urls = arguments.get("urls", [])

    # 参数验证
    if not files and not urls:
        return [TextContent(
            type="text",
            text="错误：必须提供files或urls参数，至少一个"
        )]

    if len(files) + len(urls) > 50:
        return [TextContent(
            type="text",
            text="错误：单次最多支持50个文件"
        )]

    try:
        # 加载配置
        config = load_config()
        token = config["api_token"]
        poll_interval = config.get("poll_interval_seconds", 5)
        max_attempts = config.get("max_poll_attempts", 120)

        # 确定输出目录（当前工作目录）
        output_dir = Path.cwd()

        # 结果收集
        results = []
        errors = []

        # 处理本地文件
        if files:
            batch_id, uploaded_files = upload_local_files(files, token)

            # 轮询结果
            poll_data = poll_results(batch_id, token, poll_interval, max_attempts)

            # 下载并提取markdown
            for item in poll_data["extract_result"]:
                if item["state"] == "done":
                    md_path = download_and_extract_markdown(
                        item["full_zip_url"],
                        item["file_name"],
                        output_dir
                    )
                    results.append({
                        "original_file": item["file_name"],
                        "markdown_path": str(md_path),
                        "status": "done"
                    })
                else:
                    error_code = str(item.get("err_msg", "unknown"))
                    error_info = ERROR_CODE_MAP.get(error_code, {
                        "message": item.get("err_msg", "解析失败"),
                        "solution": "请查看API文档或联系支持"
                    })
                    errors.append({
                        "original_file": item["file_name"],
                        "error_code": error_code,
                        "error_message": error_info["message"],
                        "solution": error_info["solution"]
                    })

        # 处理URL文件
        if urls:
            batch_id = submit_urls(urls, token)

            # 轮询结果
            poll_data = poll_results(batch_id, token, poll_interval, max_attempts)

            # 下载并提取markdown
            for item in poll_data["extract_result"]:
                if item["state"] == "done":
                    md_path = download_and_extract_markdown(
                        item["full_zip_url"],
                        item["file_name"],
                        output_dir
                    )
                    results.append({
                        "original_file": item["file_name"],
                        "markdown_path": str(md_path),
                        "status": "done"
                    })
                else:
                    error_code = str(item.get("err_msg", "unknown"))
                    error_info = ERROR_CODE_MAP.get(error_code, {
                        "message": item.get("err_msg", "解析失败"),
                        "solution": "请查看API文档或联系支持"
                    })
                    errors.append({
                        "original_file": item["file_name"],
                        "error_code": error_code,
                        "error_message": error_info["message"],
                        "solution": error_info["solution"]
                    })

        # 构建响应
        response = {
            "success": len(errors) == 0,
            "results": results,
            "errors": errors
        }

        return [TextContent(
            type="text",
            text=json.dumps(response, indent=2, ensure_ascii=False)
        )]

    except Exception as e:
        return [TextContent(
            type="text",
            text=f"执行失败: {str(e)}"
        )]


async def main():
    """主函数"""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="mineru-parser",
                server_version="1.0.0",
                capabilities=ServerCapabilities(
                    tools=ToolsCapability()
                )
            )
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
