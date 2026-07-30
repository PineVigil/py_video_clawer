import json
import os
import re

import requests
from DrissionPage import ChromiumPage
from tqdm import tqdm

from core.downloader_base import BaseDownloader
from core.text_utils import clean_filename

REQUEST_TIMEOUT = 30  # 秒

# 页面请求头 — 用于 DrissionPage 访问页面
COOKIE_STR = (
    "eas_sid=k1R7l7O2i3O5c5A527x8m3B3v2; pgv_pvid=6425059952; "
    "pac_uid=0_KmXx353aDFQed; lv_play_index=17; appuser=AF05BDB366610CC7; "
    "_qimei_uuid42=1a416143733100afb28e80a480bc05a51c900704a1; RK=raoGuNFF/r; "
    "ptcz=12b4f8ead3c325057a62fc585d213198ad451cabe4d35a2d3c4408804b4c2602; "
    "_qimei_i_3=7fd32ed3c15206d9c3c1aa395b827ae3f1edf0f810590185e1dc215a27c2716830323e943c89e29f83ac; "
    "_qimei_fingerprint=b554aad5b7f0a7da189da1b336bd1e3a; "
    "_qimei_h38=39687a6fb28e80a480bc05a50200000a01a417; "
    "qq_domain_video_guid_verify=3d8d4db7b64a97e4add3229240d6b3ff; "
    "_qimei_q32=25cdd3cc0e9a6844892aef5c25d135b0; "
    "_qimei_q36=c1f2e5b338906a0601b1dfd8300014c1880e; "
    "fqm_pvqid=94fc8d31-cb5a-41b1-92e4-96af5442ff91; "
    "o_minduid=KSw2_veerYHmAdFHIdg2WRinsxH61jDF; "
    "ad_session_id=ia5nxjreyppao; "
    "a_sk__07__15d45fa36b498329=01546563636361616364646c; "
    "a_pk__04=39687a6fb28e80a480bc05a50200000a01a417; "
    "LZCturn=466; LPSJturn=129; LBSturn=677; LVINturn=905; "
    "LPHLSturn=961; LPPBturn=161; LZTturn=651; "
    "pgv_info=ssid=s4907122244; "
    "_qimei_i_2=74fc4bd1940c528ec4c5fd33538d73e6a6eea2f1130902d6e2db205b2693206d6530369d3089b7a78baa; "
    "_qimei_i_1=73e06a819c5c58dc9091a862598c26e8f7bfa0f912095082b1de2d582493206c6163669539d8e6ddd1bff286; "
    "Lturn=554; LKBturn=662; LPVLturn=86; LPLFturn=190; LDERturn=470"
)

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36 Edg/147.0.0.0"
)

# CDN 下载请求头 — 精简版，去掉了浏览器专属的 sec-fetch-* 等可能触发 403 的头
def _cdn_headers(referer: str = "https://v.qq.com/") -> dict:
    return {
        "User-Agent": UA,
        "Referer": referer,
        "Origin": "https://v.qq.com",
        "Accept": "*/*",
        "Accept-Encoding": "identity",  # 不压缩，避免 ts 合并时损坏
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Cookie": COOKIE_STR,
    }


def _parse_body(raw_body):
    """兼容处理 DrissionPage 返回的响应体：可能是 str / bytes / dict。"""
    # 已经是 dict，直接返回
    if isinstance(raw_body, dict):
        return raw_body

    # str 或 bytes，尝试解析 JSON
    text = raw_body.decode("utf-8") if isinstance(raw_body, bytes) else raw_body
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise ValueError(f"响应体不是合法的 JSON: {text[:200]}")


def _extract_vinfo(data: dict) -> dict:
    """从响应数据中提取 vinfo 字段（腾讯视频的嵌套 JSON 字符串）。"""
    # 尝试直接取值
    if "vinfo" in data:
        vinfo_raw = data["vinfo"]
        return json.loads(vinfo_raw) if isinstance(vinfo_raw, str) else vinfo_raw

    # 兜底：遍历查找包含 vinfo 的键
    for key, value in data.items():
        if isinstance(value, str) and "vinfo" in value:
            return json.loads(value)
        if isinstance(value, dict):
            result = _extract_vinfo(value)
            if result:
                return result
    raise KeyError("响应数据中未找到 vinfo 字段")


def download_txsp_video(video_url: str):
    """下载腾讯视频的 m3u8 切片并合并为 mp4。

    参数:
        video_url: 腾讯视频页面地址，如 https://v.qq.com/x/cover/xxx/xxx.html
    """
    dp = ChromiumPage()
    try:
        # 1. 监听代理请求，获取视频信息接口的响应
        dp.listen.start("proxyhttp")
        dp.get(video_url, timeout=REQUEST_TIMEOUT)
        print("等待数据包...")
        res = dp.listen.wait(timeout=REQUEST_TIMEOUT)

        # 2. 解析响应体（兼容 str / dict 类型）
        data = _parse_body(res.response.body)

        # 3. 提取 vinfo 并获取视频信息
        vinfo = _extract_vinfo(data)
        title = vinfo["vl"]["vi"][0]["ti"]
        m3u8_url = vinfo["vl"]["vi"][0]["ul"]["ui"][-1]["url"]

        print(f"标题: {title}")
        print(f"m3u8 地址: {m3u8_url}")

        # 4. 下载 m3u8 文件（m3u8 的 Referer 需要指向页面地址）
        print("正在获取 m3u8 播放列表...")
        m3u8_headers = _cdn_headers(referer=video_url)
        m3u8_resp = requests.get(m3u8_url, headers=m3u8_headers, timeout=REQUEST_TIMEOUT)
        m3u8_resp.raise_for_status()
        m3u8 = m3u8_resp.text
        # 打印前几行确认 m3u8 内容正确
        print("\n".join(m3u8.strip().splitlines()[:8]))

        # 5. 解析 ts 切片列表
        # m3u8 中 ts 可能是相对路径也可能是绝对路径
        ts_list = re.findall(r",\n(.*?)\n#", m3u8)
        if not ts_list:
            # 尝试更宽松的匹配：非 # 开头且以 .ts 结尾的行
            ts_list = re.findall(r"^(?!\#)(.+?\.ts)", m3u8, re.MULTILINE)
        if not ts_list:
            raise ValueError(
                "未从 m3u8 中解析到 ts 切片列表。"
                "请检查：\n1. Cookie 是否过期\n2. m3u8 格式是否变化\n"
                f"m3u8 前 500 字符:\n{m3u8[:500]}"
            )

        # ts URL：如果已经是完整 URL 则直接使用，否则拼接
        if ts_list[0].startswith("http"):
            ts_urls = ts_list
        else:
            ts_base = "/".join(m3u8_url.split("/")[:-1]) + "/"
            ts_urls = [ts_base + ts for ts in ts_list]

        print(f"共 {len(ts_urls)} 个切片，开始下载...")

        # 6. 下载所有 ts 切片并合并
        safe_title = clean_filename(title)
        save_dir = os.path.join("tvideo")
        BaseDownloader.ensure_dir(save_dir)
        save_path = os.path.join(save_dir, f"{safe_title}.mp4")

        # ts 切片的 Referer 设置为 m3u8 所在域名
        ts_headers = _cdn_headers(referer="https://v.qq.com/")
        with open(save_path, "wb") as f:
            for ts_url in tqdm(ts_urls, desc="下载切片"):
                ts_resp = requests.get(
                    ts_url, headers=ts_headers, timeout=REQUEST_TIMEOUT
                )
                ts_resp.raise_for_status()
                f.write(ts_resp.content)

        print(f"\n视频已保存至: {save_path}")

    except Exception as e:
        print(f"下载失败: {e}")
        raise
    finally:
        # 确保浏览器被关闭，避免残留进程
        dp.quit()


# ==================== 直接运行 ====================
if __name__ == "__main__":
    download_txsp_video(
        "https://v.qq.com/x/cover/324olz7ilvo2j5f/i00350r6rf4.html"
    )
