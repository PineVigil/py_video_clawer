import sys
import os

# 尝试导入本地配置文件（含敏感 Cookie，不上传 Git）
try:
    from config.local_config import BILI_COOKIE, TX_COOKIE
except ImportError:
    BILI_COOKIE = ""
    TX_COOKIE = ""

DY_HEADERS = {
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
    "referer": "https://www.douyin.com/",
}

BILI_HEADERS = {
    "cookie": BILI_COOKIE,
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0",
    "referer": "https://www.bilibili.com/",
}

TX_HEADERS = {
    "accept": "application/json",
    "accept-encoding": "gzip, deflate, br, zstd",
    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
    "content-length": "512",
    "content-type": "application/json",
    "cookie": TX_COOKIE,
    "h38": "39687a6fb28e80a480bc05a50200000a01a417",
    "h42": "1a416143733100afb28e80a480bc05a51c900704a1",
    "origin": "https://v.qq.com",
    "priority": "u=1, i",
    "referer": "https://v.qq.com/",
    "sec-ch-ua": "\"Microsoft Edge\";v=\"147\", \"Not.A/Brand\";v=\"8\", \"Chromium\";v=\"147\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-site",
    "trpc-trans-info": "{\"trpc-env\":\"\"}",
    "uk": "DCAxFeb05pDmvvCtOP3B8IOqDrUH5%2F8iba2rGpMQCKc1fiNs1bNqc1%2B25lCq2WNwYweR85Vp52Gy%0Az%2FekG7RB%2FIOvAraF5bG0MM2qNIBGWac3GQMh2vbpH1v%2F4xQ3sXJ1HA0AkYqq4IDwudOpN8OQywRr%0ASr1Ym%2BZqZ9%2FsNWBWGNPmGCuj%2FGV1D1ho9BsiwAflDAkUiYTxmQP7k%2FexG7zX6pOjEfoO5dR3ab2q%0ANBLAXfctORJ4q%2Bxtex%2B64TY0sjAmeh0A7H2m41DwudQ0G7zB8scOQY%2Fbgu0rD8qjSAfcQ%2FcsNsqh%0AlflubIdz%2BSY0smN7YwsR9G%2Fq41DmudRjOeDV82WvDNMM4%2BPwN%2Bp2Pl1WUfYiKQrs29Vlcx%2B64Ie7%0AsXJteSjS7Z%2F67VPuud7pG83B82e%2FAdKf%2BrFxaa2rPSqTWN4lGsNyq%2BfoYIS%2F%2BSY2sWN7Yx7f5k%2Fq%0A7Vgvk%2Fe1OcPb4IsyEdwf4MZiZK22KAfBX%2BR9N31rxuUgKw998wiqs3bmdwsf5k%2Fv7Vgrk%2Fe1NPPb%0A710%2FCNAf9MPvfLxmGl%2FDJC%3D%3D",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36 Edg/147.0.0.0",
}
