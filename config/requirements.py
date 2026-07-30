import subprocess
import sys
# 所需的第三方库
required_libraries = [
    "requests",
    "DrissionPage",
]
# 自动安装所有库
for lib in required_libraries:
    subprocess.check_call([sys.executable, "-m", "pip", "install", lib])

print("\033[31m所有库安装完成！")