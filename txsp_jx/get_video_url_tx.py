from DrissionPage import ChromiumPage
import json
import os
import sys
import time
import requests
from urllib.parse import urljoin

# 确保从项目根目录运行时能找到 core 模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.constants import TX_HEADERS

#获取请求的数据包
def get_data(url):
    # url = 'https://v.qq.com/x/cover/324olz7ilvo2j5f/i00350r6rf4.html'
    dp = ChromiumPage()
    dp.listen.start('trpc.vector_layout.page_view.PageService/')
    dp.get(url)
    res = dp.listen.wait()
    json_data = res.response.body
    return json_data

#获取总集数和总分组数，返回值：总集数和总分组数
def get_total(first_url):
    dp = ChromiumPage()
    dp.listen.start('trpc.vector_layout.page_view.PageService/')
    dp.get(first_url)
    res = dp.listen.wait()
    json_data = res.response.body
    # 解析 tabs 数据
    params = json_data['data']['CardList'][4]['params']
    tabs_str = params.get('tabs', '[]')
    # 第一步：修复转义字符
    tabs_str_clean = tabs_str.replace('\\', '')
    # 第二步：转成列表
    tabs = json.loads(tabs_str_clean)
    print(f"共{tabs[-1]['end']}集，{len(tabs)}个集数分组")
    return tabs[-1]['end'],len(tabs),json_data
    # for tab in tabs:
        # if 'page_context' in tab:
        #     fixed_context = tab['page_context'].replace('u0026', '&')
        #     tab['page_context'] = fixed_context
        # print(f"\n===== {tab['begin']}-{tab['end']}集 =====")
    #         body = {"page_context": tab['page_context']}
    #         print(body)


'''获取对应集数分组下的每一集的cid和vid，并拼接成视频url'''
def get_episode_data(json_data):
    episode_data_list=json_data['data']['CardList'][4]['children_list']
    print(len(episode_data_list))
    for i in range(len(episode_data_list)):
        episode_data_dict = episode_data_list[f'{i}']['cards'][0]['params']
        card_render_item_type=episode_data_dict['card_render@item_type']
        if card_render_item_type=='1':
            play_title=episode_data_dict['play_title']
            cid=episode_data_dict['cid']
            vid=episode_data_dict['vid']
            url = urljoin("https://v.qq.com/x/cover/", f"{cid}/{vid}.html")
            print(play_title,url)

if __name__ == '__main__':
    all_url_list=[]
    first_url = 'https://v.qq.com/x/cover/324olz7ilvo2j5f/i00350r6rf4.html'
    #first_url = 'https://v.qq.com/x/cover/mzc00200djsz2lc/v4101x7kpg5.html'
    all_url_list.append(first_url)
    count_episode,len_tabs,first_data=get_total(first_url=first_url)
    dp = ChromiumPage()
    dp.get(first_url)
    time.sleep(1)
    btns = dp.eles('.tab-node')
    for i in range(len_tabs-1):
        btns[i].click(by_js=True)
        time.sleep(1)
        #点击第一集
        btns_1 = dp.eles('.episode-item normal-font')
        btns_1[0].click(by_js=True)
        time.sleep(1)
        current_url=dp.url
        all_url_list.append(current_url)
    print(all_url_list)
    for url in all_url_list:
        json_data=get_data(url)
        get_episode_data(json_data)

