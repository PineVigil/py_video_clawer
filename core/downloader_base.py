import os
import requests


class BaseDownloader:
    def __init__(self, headers: dict):
        self.headers = headers

    @staticmethod
    def ensure_dir(path: str):
        os.makedirs(path, exist_ok=True)

    def get_text(self, url: str) -> str:
        response = requests.get(url=url, headers=self.headers)
        response.raise_for_status()
        return response.text

    def get_binary(self, url: str) -> bytes:
        response = requests.get(url=url, headers=self.headers)
        response.raise_for_status()
        return response.content
