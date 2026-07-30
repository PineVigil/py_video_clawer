import re


def clean_filename(filename: str) -> str:
    """清洗文件名，避免 Windows 非法字符。"""
    illegal_chars = r"[\\/:*?\"<>|\n\r\t]"
    clean_name = re.sub(illegal_chars, "_", filename).strip()
    if len(clean_name) > 200:
        clean_name = clean_name[:200]
    return clean_name or "unknown_video"


def link_clear(input_url: str):
    """提取抖音/B站链接，提取不到返回 None。"""
    pattern = r"(https://v\.douyin\.com/\S+|https://www\.bilibili\.com/video/\S+|https://b23\.tv/\S+)"
    result = re.search(pattern, input_url)
    if result:
        return result.group()
    print("未找到抖音/B站链接")
    return None
