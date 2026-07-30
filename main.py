from dy_downloader import DouyinDownloader
from bli_downloader import BilibiliDownloader
import sys
from core.text_utils import link_clear


class VideoCrawlerApp:
    def __init__(self):
        self.dy_downloader = DouyinDownloader()
        self.bili_downloader = BilibiliDownloader()

    @staticmethod
    def get_input_url():
        return input("请输入网址（退出请输入q）：")

    def dispatch_download(self, clear_link):
        if "douyin" in clear_link:
            self.dy_downloader.download(clear_link)
        elif "bilibili" in clear_link or "b23" in clear_link:
            self.bili_downloader.download(clear_link)
        else:
            print("暂不支持该链接")

    def run(self):
        while True:
            input_url = self.get_input_url()
            if input_url == "q":
                sys.exit()

            clear_link = link_clear(input_url)
            if not clear_link:
                continue

            print(f"正则匹配网址为：{clear_link}")
            self.dispatch_download(clear_link)


if __name__ == "__main__":
    VideoCrawlerApp().run()
