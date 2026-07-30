from DrissionPage import ChromiumPage
import time

# 初始化浏览器
page = ChromiumPage()

url = "https://v.qq.com/x/cover/324olz7ilvo2j5f/i00350r6rf4.html"
page.get(url)

# 等待页面加载
time.sleep(5)

# ==========================
# 点击 31-60 选集按钮（最稳）
# ==========================
try:
    # 最后兜底：按class序号点击
    btns = page.eles('.tab-node')
    btns[6].click(by_js=True)
    print("✅ 兜底方案点击成功")
    #点击第一集
    btns_1 = page.eles('.episode-item normal-font')
    btns_1[0].click(by_js=True)
except:
    # 失败用强制JS点击
    btn = page.ele('text:31-60')
    btn.click(by_js=True)
    print("✅ JS强制点击成功")
