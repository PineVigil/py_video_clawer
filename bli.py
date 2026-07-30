import json
import os
import re
import subprocess
import sys
import time

import requests

from core.constants import BILI_HEADERS
from core.downloader_base import BaseDownloader
from core.text_utils import clean_filename, link_clear


class BilibiliDownloader(BaseDownloader):
    def __init__(self):
        super().__init__(BILI_HEADERS)

    # 获取数据包（通过 API 获取，不依赖页面 __playinfo__）
    def get_data_pack(self, clear_link):
        # 从链接中提取 bvid
        bvid_match = re.search(r'(?:BV|bv)([A-Za-z0-9]+)', clear_link)
        if not bvid_match:
            raise ValueError(f"无法从链接中提取 bvid: {clear_link}")
        bvid = 'BV' + bvid_match.group(1)

        # 1. 通过 API 获取视频信息 (aid, cid, title)
        view_url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
        view_resp = requests.get(view_url, headers=self.headers)
        view_resp.raise_for_status()
        view_data = view_resp.json()

        if view_data.get("code") != 0:
            raise Exception(f"获取视频信息失败: {view_data.get('message')}")

        video_info = view_data["data"]
        aid = video_info["aid"]
        cid = video_info["cid"]
        title = video_info["title"]

        # 2. 通过 API 获取音视频流地址
        play_url = f"https://api.bilibili.com/x/player/playurl?bvid={bvid}&cid={cid}&qn=80&fnval=4048&fourk=1"
        play_resp = requests.get(play_url, headers=self.headers)
        play_resp.raise_for_status()
        play_data = play_resp.json()

        if play_data.get("code") != 0:
            raise Exception(f"获取音视频流失败: {play_data.get('message')}")

        print(f"正在获取: {title}")
        return title, play_data

    # 获取音视频信息
    @staticmethod
    def get_info(title, data):
        video_url = data["data"]["dash"]["video"][0]["baseUrl"]
        audio_url = data["data"]["dash"]["audio"][0]["baseUrl"]
        return title, video_url, audio_url

    # 保存音视频
    def save(self, title, video_url, audio_url):
        self.ensure_dir("b_video")
        self.ensure_dir("b_audio")
        safe_title = clean_filename(title)
        with open("b_video/" + safe_title + ".mp4", "wb") as f:
            f.write(self.get_binary(video_url))
            print("视频保存成功")
        with open("b_audio/" + safe_title + ".mp3", "wb") as f:
            f.write(self.get_binary(audio_url))
            print("音频保存成功")
        return safe_title

    @staticmethod
    def merge_media(safe_title):
        print("准备合并音视频...")
        time.sleep(2)
        os.makedirs("video", exist_ok=True)
        command = [
            "ffmpeg",
            "-hide_banner",
            "-i",
            f"b_video\\{safe_title}.mp4",
            "-i",
            f"b_audio\\{safe_title}.mp3",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-shortest",
            "-y",
            f"video\\{safe_title}.mp4",
        ]
        subprocess.run(command)
        print("音视频合并成功")

    def download(self, clear_link):
        title, data = self.get_data_pack(clear_link)
        v_title, v_url, a_url = self.get_info(title, data)
        safe_title = self.save(v_title, v_url, a_url)
        self.merge_media(safe_title)


# ==================== 兼容旧接口 ====================
def get_data_pack(clear_link):
    return BilibiliDownloader().get_data_pack(clear_link)


def get_info(title, data):
    return BilibiliDownloader().get_info(title, data)


def run_bli_download(clear_link):
    BilibiliDownloader().download(clear_link)


# ==================== 调用 ====================
if __name__ == "__main__":
    input_url = input("请输入网址（退出请输入q）：")
    if input_url == 'q':
        sys.exit()
    else:
        clear_link = link_clear(input_url)
        print(f'正则匹配网址为：{clear_link}')
        run_bli_download(clear_link)
