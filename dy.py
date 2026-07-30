import requests
import time
from DrissionPage import ChromiumPage, ChromiumOptions
import sys
from core.constants import DY_HEADERS
from core.download import download_with_progress, download_with_progress_no_total
from core.text_utils import clean_filename, link_clear
from core.downloader_base import BaseDownloader


class DouyinDownloader(BaseDownloader):
    def __init__(self):
        super().__init__(DY_HEADERS)

    # 获取数据包
    def get_data_pack(self, clear_link):
        try:
            co = ChromiumOptions()
            co.set_argument("--headless")
            dp = ChromiumPage(co)
        except Exception as e:
            raise RuntimeError("打开浏览器失败") from e

        try:
            dp.listen.start(targets=["mix/aweme/", "detail/", "post/"])
            print("正在监听")
        except Exception:
            print("")

        try:
            dp.get(clear_link)
            print("等待获取数据包")
        except Exception:
            print("请求发送失败")

        try:
            packet = dp.listen.wait()
            print("已获取数据包")
        except Exception as e:
            raise RuntimeError("获取数据包失败") from e

        time.sleep(1)
        return packet.response.body

    # 获取视频信息
    @staticmethod
    def get_info(data):
        title = ""
        v_url = ""
        for item in data:
            if item == "aweme_list":
                info_list = data["aweme_list"][0]
                title = info_list["desc"]
                v_url = info_list["video"]["play_addr"]["url_list"][0]
                print("包特征:awme_list")
            elif item == "aweme_detail":
                info_list = data["aweme_detail"]
                title = info_list["desc"]
                v_url = info_list["video"]["play_addr"]["url_list"][0]
                print("包特征:awme_detail")
        return title, v_url

    # 保存视频
    def save_video(self, clean_title, v_url):
        self.ensure_dir("video")
        file_path = f"video\\{clean_title}.mp4"
        try:
            response = requests.head(v_url, headers=self.headers, allow_redirects=True)
            total_size = int(response.headers.get("Content-Length", 0))
            if total_size == 0:
                print("无法获取视频总大小，将直接下载...")
                download_with_progress_no_total(v_url, file_path, headers=self.headers)
                return

            download_with_progress(v_url, file_path, total_size, headers=self.headers)
            print("\n视频已保存")
        except Exception as e:
            print(f"保存失败：{str(e)}")

    def download(self, clear_link):
        data = self.get_data_pack(clear_link)
        print(len(data), type(data))
        v_title, v_url = self.get_info(data)
        print(f"视频简介：{v_title},\n视频直链：{v_url}")
        clean_title = clean_filename(v_title)
        self.save_video(clean_title, v_url)


def run_dy_download(clear_link):
    """兼容旧接口。"""
    DouyinDownloader().download(clear_link)

# ==================== 调用 ====================
if __name__ == "__main__":
    #获取网址
    input_url = input("请输入网址（退出请输入q）：")
    if input_url=='q':
        sys.exit()
    else:
        clear_link = link_clear(input_url)
        print(f'正则匹配网址为：{clear_link}')
        run_dy_download(clear_link)