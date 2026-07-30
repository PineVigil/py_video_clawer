import re
import time

import requests

from bli_downloader import BilibiliDownloader
from core.constants import BILI_HEADERS
from core.text_utils import clean_filename

# 清洗HTML标签的函数
def clean_html(text):
    return re.sub(r'<.*?>', '', text)  # 去掉所有<...>标签


def bilibili_search(keyword, page=1):
    url = "https://api.bilibili.com/x/web-interface/search/type"
    params = {
        "search_type": "video",
        "keyword": keyword,
        "page": page,
    }
    try:
        response = requests.get(url, headers=BILI_HEADERS, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("code") != 0:
            print("请求失败：", data.get("message"))
            return []

        video_items = data["data"]["result"]
        return video_items

    except Exception as e:
        print("请求出错：", e)
        return []

class BilibiliMusicDownloader:
    def __init__(self):
        self.video_downloader = BilibiliDownloader()

    @staticmethod
    def save(title, audio_url):
        BilibiliDownloader.ensure_dir("music")
        safe_title = clean_filename(title)
        with open("music/" + safe_title + ".mp3", "wb") as f:
            f.write(requests.get(audio_url, headers=BILI_HEADERS).content)
            print("音频保存成功")

    def download_by_url(self, video_url, output_name=None):
        title, json_data = self.video_downloader.get_data_pack(video_url)
        real_title, _, audio_url = self.video_downloader.get_info(title, json_data)
        final_name = output_name if output_name else real_title
        self.save(final_name, audio_url)

    def download_by_search(self, search_keyword):
        print(f"正在搜索：{search_keyword}")
        videos = bilibili_search(search_keyword)
        r_url = []
        for i, video in enumerate(videos[:10], 1):
            clean_title = clean_html(video["title"])
            print(
                f"【{i}】{clean_title} \033[31m时长：{video['duration']}\033[0m "
                f"\033[32m喜欢：{video['favorites']}\033[0m \033[33m播放量：{video['play']}\033[0m "
                f"\033[34mUP主：{video['author']}\033[0m"
            )
            r_url.append(f"https://www.bilibili.com/video/{video['bvid']}")
            time.sleep(0.2)

        order = input("请输入你要下载的序号（输入key以搜索关键词命名，默认为视频标题命名）：")
        if order != "key":
            if order in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]:
                self.download_by_url(r_url[int(order) - 1])
            else:
                print("输入数字")
        else:
            order1 = input("请输入你要下载的序号（搜索关键词命名）：")
            self.download_by_url(r_url[int(order1) - 1], output_name=search_keyword)
# ==================== 调用 ====================
if __name__ == "__main__":
    search_keyword = input("请输入搜索关键词：")
    BilibiliMusicDownloader().download_by_search(search_keyword)

