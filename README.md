# 视频下载工具

支持 B站 / 抖音 的视频和音频下载，提供 GUI 和命令行两种使用方式。

## 功能

| 平台 | 视频下载 | 音乐下载 | 批量下载 |
|------|:--:|:--:|:--:|
| B 站 | ✅ | ✅ | ✅ (音乐) |
| 抖音 | ✅ | - | - |

## 安装

```bash
pip install requests DrissionPage PySide6 tqdm
```

**额外依赖：**
- B 站视频下载需要 [ffmpeg](https://ffmpeg.org/) 合并音视频
- 抖音下载需要 Chrome 或 Edge 浏览器

## 配置

在 `config/` 目录下创建 `local_config.py`，填入你的 Cookie：

```python
BILI_COOKIE = "你的B站Cookie"
TX_COOKIE = "你的腾讯视频Cookie"  # 可选，腾讯视频功能未集成
```

> 本地配置文件不会被上传到 Git 仓库。

## 使用

### GUI 模式

```bash
python gui.py
```

### 命令行模式

```bash
# 下载视频（自动识别链接平台）
python main.py

# B 站音乐搜索下载
python bmusic.py
```

## 目录说明

```
├── gui.py            # GUI 主程序
├── main.py           # 命令行入口
├── bli.py            # B站视频下载
├── bmusic.py         # B站音乐下载
├── dy.py             # 抖音下载
├── core/             # 公共模块（下载、工具函数）
├── config/           # 配置文件
├── txsp_jx/          # 腾讯视频解析（实验性，未集成）
└── video/ / music/   # 下载输出目录
```

## License

MIT
