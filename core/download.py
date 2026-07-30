import requests
from tqdm import tqdm


def download_with_progress(url, file_path, total_size, headers):
    """带进度显示的下载函数（已知总大小）。"""
    with requests.get(url, headers=headers, stream=True) as response:
        response.raise_for_status()
        with open(file_path, "wb") as f, tqdm(
            total=total_size, unit="B", unit_scale=True, unit_divisor=1024,
            desc="下载进度", bar_format="{desc}: {percentage:.1f}% {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]"
        ) as pbar:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
                    pbar.update(len(chunk))


def download_with_progress_no_total(url, file_path, headers):
    """带进度显示的下载函数（未知总大小）。"""
    with requests.get(url, headers=headers, stream=True) as response:
        response.raise_for_status()
        with open(file_path, "wb") as f, tqdm(
            unit="B", unit_scale=True, unit_divisor=1024, desc="已下载",
            bar_format="{desc}: {n_fmt} [{elapsed}, {rate_fmt}]"
        ) as pbar:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
                    pbar.update(len(chunk))
