"""
腾讯视频批量下载 — 把搜索选剧、获取集数、逐集下载串起来。
不改动同目录下其他文件的代码逻辑，只做组合调用。
"""
import json
import os
import sys
import time
from urllib.parse import quote, urljoin

from DrissionPage import ChromiumPage

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 复用现有模块的核心功能
from movie_jx_dl_tx import download_txsp_jx
from get_video_url_tx import get_data, get_total, get_episode_data


# ==================== 第一步：搜索选剧 ====================
def search_show(keyword: str = None) -> str:
    """搜索腾讯视频，让用户选择版本，返回第一集播放地址。"""
    if keyword is None:
        keyword = input("请输入剧名关键词: ").strip()

    url = f"https://v.qq.com/x/search/?q={quote(keyword)}"
    dp = ChromiumPage()
    dp.listen.start("pbaccess.video.qq.com/")
    dp.get(url)

    # 循环等待，跳过广告等无用响应，直到拿到搜索结果
    itemList = []
    for _ in range(10):
        res = dp.listen.wait(timeout=10)
        if not res or not hasattr(res, "response"):
            continue
        json_data = res.response.body
        if not isinstance(json_data, dict):
            continue
        # 尝试提取搜索结果
        try:
            itemList = json_data["data"]["areaBoxList"][0]["itemList"]
            break
        except (KeyError, IndexError, TypeError):
            continue

    if not itemList:
        raise RuntimeError("未搜索到任何结果，请检查关键词或 Cookie")

    print(f"共找到 {len(itemList)} 个版本：")
    print("-" * 50)
    for idx, item in enumerate(itemList, 1):
        title = item["videoInfo"]["title"]
        showName = item["videoInfo"]["playSites"][0]["showName"]
        print(f"{idx}. {title} ({showName})")

    print("-" * 50)
    choice = input("请输入序号选择版本: ")
    idx = int(choice) - 1
    if not (0 <= idx < len(itemList)):
        raise ValueError("序号超出范围")

    selected = itemList[idx]
    title = selected["videoInfo"]["title"]
    showName = selected["videoInfo"]["playSites"][0]["showName"]
    if showName != "腾讯视频":
        raise RuntimeError(f"{title} 暂无腾讯视频播放地址")

    one_url = selected["videoInfo"]["playSites"][0]["episodeInfoList"][0]["url"]
    print(f"\n选择的版本: {title}")
    print(f"第一集地址: {one_url}")
    return one_url


# ==================== 第二步：收集所有集URL ====================
def collect_all_episode_urls(first_url: str) -> list:
    """收集一部剧所有集的播放地址列表。"""
    # 获取总集数和分组数
    count_episode, len_tabs, first_data = get_total(first_url=first_url)

    # 收集各分组代表 URL（原有的点击翻页逻辑）
    group_urls = [first_url]
    dp = ChromiumPage()
    try:
        dp.get(first_url)
        time.sleep(1)
        btns = dp.eles(".tab-node")
        for i in range(len_tabs - 1):
            btns[i].click(by_js=True)
            time.sleep(1)
            btns_1 = dp.eles(".episode-item normal-font")
            btns_1[0].click(by_js=True)
            time.sleep(1)
            group_urls.append(dp.url)
    finally:
        dp.quit()

    # 从每个分组 URL 获取该分组下所有集的地址
    all_episode_urls = []
    for gurl in group_urls:
        json_data = get_data(gurl)
        episode_data_list = json_data["data"]["CardList"][4]["children_list"]
        for i in range(len(episode_data_list)):
            item = episode_data_list[f"{i}"]["cards"][0]["params"]
            if item.get("card_render@item_type") == "1":
                ep_url = urljoin(
                    "https://v.qq.com/x/cover/",
                    f'{item["cid"]}/{item["vid"]}.html',
                )
                all_episode_urls.append((item["play_title"], ep_url))

    print(f"\n共 {len(all_episode_urls)} 集：")
    for title, url in all_episode_urls:
        print(f"  {title}  {url}")

    return all_episode_urls


# ==================== 第三步：选集 ====================
def select_episodes(episode_list: list) -> list:
    """让用户选择要下载的集数，支持：全部下载 / 范围(1-5) / 指定集(1,3,5)。"""
    total = len(episode_list)
    print(f"\n共 {total} 集，可输入：")
    print("  - 直接回车 → 下载全部")
    print("  - 1-5      → 下载第 1 到第 5 集")
    print("  - 1,3,5    → 下载第 1、3、5 集")
    choice = input("请选择: ").strip()

    if not choice:
        return episode_list

    selected = set()
    for part in choice.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            for n in range(int(a), int(b) + 1):
                if 1 <= n <= total:
                    selected.add(n - 1)
        else:
            n = int(part)
            if 1 <= n <= total:
                selected.add(n - 1)

    result = [episode_list[i] for i in sorted(selected)]
    if not result:
        raise ValueError("未选中任何有效集数")

    print(f"已选 {len(result)} 集: {[ep[0] for ep in result]}")
    return result


# ==================== 第四步：逐集下载 ====================
def batch_download(episode_list: list, save_dir: str = "tvideo"):
    """批量下载选中的集。"""
    total = len(episode_list)
    for i, (title, url) in enumerate(episode_list, 1):
        print(f"\n{'=' * 50}")
        print(f"[{i}/{total}] 开始下载: {title}")
        print(f"地址: {url}")
        try:
            download_txsp_jx(url, save_dir)
        except Exception as e:
            print(f"❌ 下载失败 [{title}]: {e}")


# ==================== 主流程 ====================
if __name__ == "__main__":
    # 1. 搜索选剧
    first_url = search_show()

    # 2. 收集所有集 URL
    print("\n正在收集所有集数...")
    episode_list = collect_all_episode_urls(first_url)

    # 3. 选集
    selected = select_episodes(episode_list)

    # 4. 逐集下载
    batch_download(selected)
