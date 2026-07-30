'''
通过输入关键词，调用腾讯视频搜索接口获取所有剧集的版本，用户捅咕选择对应的序号进行版本选择
'''
from DrissionPage import ChromiumPage
q = "吞噬星空"
url = f'https://v.qq.com/x/search/?q=%E5%90%9E%E5%99%AC%E6%98%9F%E7%A9%BA'

dp=ChromiumPage()
dp.listen.start('pbaccess.video.qq.com/')
dp.get(url)
res=dp.listen.wait()
json_data=res.response.body
itemList=json_data['data']['areaBoxList'][0]['itemList']
print(f"共找到 {len(itemList)} 个版本：")
print("-" * 50)
for idx, item in enumerate(itemList, 1):
    title = item['videoInfo']['title']
    showName = item['videoInfo']['playSites'][0]['showName']
    if showName == '腾讯视频':
        one_url = item['videoInfo']['playSites'][0]['episodeInfoList'][0]['url']
        print(f"{idx}. {title} ({showName})")
    else:
        print(f"{idx}. {title} ({showName})")

print("-" * 50)
choice = input("请输入序号选择版本: ")
try:
    idx = int(choice) - 1
    if 0 <= idx < len(itemList):
        selected = itemList[idx]
        title = selected['videoInfo']['title']
        showName = selected['videoInfo']['playSites'][0]['showName']
        if showName == '腾讯视频':
            one_url = selected['videoInfo']['playSites'][0]['episodeInfoList'][0]['url']
            print(f"\n选择的版本: {title}")
            print(f"播放地址: {one_url}")
        else:
            print(f"\n选择的版本: {title}")
            print("该版本暂无播放地址")
    else:
        print("序号超出范围")
except ValueError:
    print("输入无效，请输入数字")
