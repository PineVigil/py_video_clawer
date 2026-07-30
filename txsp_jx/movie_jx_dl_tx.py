"""
腾讯视频 — 多解析接口自动切换 + m3u8 切片下载。
依次尝试解析站列表，哪个能用就用哪个，不用手动换。
"""
import os
import re
import sys
import time

import requests
from DrissionPage import ChromiumPage
from tqdm import tqdm

# ==================== 解析接口列表（按稳定性排序） ====================
JX_SITES = [
    "https://jx.xmflv.com/?url=",              # 虾米解析
    "https://jx.playerjy.com/?url=",           # playerjy 解析
    "https://api.yueliangjx.com/?url=",        # 月亮解析
    "https://vip.bljiex.com/?url=",            # 不理解析
    "https://api.steak517.top/?url=",          # 秒播
    "https://api.78sy.cn/?url=",               # 秒播
    "https://jx.bozrc.com/?url=",              # 博泽解析
    "https://jx.aidouer.net/?url=",            # 爱豆儿解析
    "https://jx.m3u8.tv/jx/?url=",             # m3u8.tv
    "https://jiexi.071811.cc/jx.php?url=",     # 071811 解析
    "https://api.cjkj6.com/jx/?url=",          # CJKJ 解析
    "http://www.2ajx.com/vip.php?url=",        # 2a 解析 (腾讯直解)
    "https://jx.lfeifei.cn/?url=",             # lfeifei 解析
    "https://jx.xmflv.cc/?url=",               # xmflv (原始站)
]

REQUEST_TIMEOUT = 30
WAIT_TIMEOUT = 60  # 解析站加载可能需要更久

# ==================== 请求头 ====================
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36 Edg/147.0.0.0"
)


def _dn_headers(referer: str = "") -> dict:
    """构建 CDN 下载用请求头（去掉 sec-fetch-* 等浏览器专属头）。"""
    return {
        "User-Agent": UA,
        "Referer": referer,
        "Accept": "*/*",
        "Accept-Encoding": "identity",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }


def _try_get_m3u8(video_url: str) -> tuple[str, str, str]:
    """依次尝试各个解析接口，返回 (来源接口, 标题, m3u8_url)。"""
    dp = ChromiumPage()
    try:
        for site in JX_SITES:
            jx_url = site + video_url
            print(f"\n▶ 尝试: {site}...", end=" ", flush=True)
            try:
                dp.listen.start(targets=["hls/", "2000k/", ".m3u8"])
                dp.get(jx_url, timeout=REQUEST_TIMEOUT)
                print("页面已加载, 等待 m3u8 数据包...", end=" ", flush=True)
                res = dp.listen.wait(timeout=WAIT_TIMEOUT)

                body = res.response.body
                if isinstance(body, bytes):
                    body = body.decode("utf-8", errors="ignore")

                # 确认是 m3u8 内容
                if "#EXTM3U" not in body and ".m3u8" not in res.url:
                    print("✗ 未捕获到 m3u8")
                    continue

                # 从响应 URL 或内容中提取 m3u8 地址
                m3u8_url = res.url if ".m3u8" in res.url else ""
                if not m3u8_url:
                    # 尝试从 body 中提取
                    match = re.search(r"https?://[^\s\"']+\.m3u8[^\s\"']*", body)
                    if match:
                        m3u8_url = match.group()

                if not m3u8_url:
                    print("✗ 未提取到 m3u8 URL")
                    continue

                # 提取标题
                title = f"txsp_{int(time.time())}"  # 兜底标题
                title_match = re.search(r'<title>(.*?)</title>', body, re.IGNORECASE)
                if not title_match:
                    # 尝试从页面文本提取
                    title_match2 = re.search(r'title["\s:]+([^"<]+)', body)
                    if title_match2:
                        title = title_match2.group(1).strip()

                print(f"✅ 成功! m3u8={m3u8_url[:80]}...")
                return site, title, m3u8_url

            except Exception as e:
                print(f"✗ {type(e).__name__}")
                continue

        raise RuntimeError("所有解析接口均已失败，请更新接口列表或检查网络。")
    finally:
        dp.quit()


def _download_ts(m3u8_url: str, save_path: str):
    """下载 m3u8 的所有 ts 切片并合并保存。"""
    m3u8_headers = _dn_headers(referer=m3u8_url)

    # 1. 获取 m3u8 播放列表
    print("\n📥 下载 m3u8 播放列表...")
    m3u8_resp = requests.get(m3u8_url, headers=m3u8_headers, timeout=REQUEST_TIMEOUT)
    m3u8_resp.raise_for_status()
    m3u8_text = m3u8_resp.text
    print(m3u8_text[:500])

    # 2. 解析 ts 片段
    ts_list = re.findall(r",\n(.*?)\n#", m3u8_text)
    if not ts_list:
        # 备用匹配：非 # 开头的 .ts 行
        ts_list = re.findall(r"^(?!\#)(.+?\.ts)", m3u8_text, re.MULTILINE)
    if not ts_list:
        raise ValueError(f"未找到 ts 切片，m3u8 内容:\n{m3u8_text[:800]}")

    # 3. 拼接 ts URL
    if ts_list[0].startswith("http"):
        ts_urls = ts_list
    else:
        ts_base = "/".join(m3u8_url.split("/")[:-1]) + "/"
        ts_urls = [ts_base + ts for ts in ts_list]

    print(f"共 {len(ts_urls)} 个切片，开始下载...")

    # 4. 下载并合并
    os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
    ts_headers = _dn_headers(referer=m3u8_url)

    with open(save_path, "wb") as f:
        for ts_url in tqdm(ts_urls, desc="下载切片"):
            for retry in range(3):
                try:
                    ts_resp = requests.get(
                        ts_url, headers=ts_headers, timeout=REQUEST_TIMEOUT
                    )
                    ts_resp.raise_for_status()
                    f.write(ts_resp.content)
                    break
                except Exception:
                    if retry == 2:
                        raise
                    time.sleep(1)

    print(f"\n✅ 视频已保存: {save_path}")


def download_txsp_jx(video_url: str, save_dir: str = "tvideo"):
    """通过在线解析站点下载腾讯视频。

    参数:
        video_url: 腾讯视频播放页地址
        save_dir:  保存目录（默认 tvideo）
    """
    # 1. 尝试各接口获取 m3u8
    source, title, m3u8_url = _try_get_m3u8(video_url)
    print(f"\n🎯 使用接口: {source}")
    print(f"📺 视频标题: {title}")

    # 2. 下载 ts 并合并
    safe_title = re.sub(r'[\\/:*?"<>|]', "_", title).strip() or "video"
    save_path = os.path.join(save_dir, f"{safe_title}.mp4")
    _download_ts(m3u8_url, save_path)


# ==================== 直接运行 ====================
if __name__ == "__main__":
    # 默认测试链接
    DEFAULT_URL = (
        "https://v.qq.com/x/cover/tk3l27paq7sqr0z/p0036mrfj8h.html"
    )

    if len(sys.argv) > 1:
        video_url = sys.argv[1]
    else:
        video_url = input("请输入腾讯视频地址: ").strip()
        if not video_url:
            video_url = DEFAULT_URL
            print(f"使用默认地址: {DEFAULT_URL}")

    download_txsp_jx(video_url)
