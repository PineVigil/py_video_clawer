import html
import os
import sys
import time
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO

from PySide6.QtCore import QObject, QThread, Qt, Signal, Slot, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from dy import DouyinDownloader
from bli import BilibiliDownloader
from bmusic import BilibiliMusicDownloader, bilibili_search, clean_html
from core.text_utils import link_clear


class QtStreamRedirector(StringIO):
    def __init__(self, signal):
        super().__init__()
        self.signal = signal

    def write(self, text):
        if text:
            self.signal.emit(text)
        return len(text)


class DownloadWorker(QObject):
    log = Signal(str)
    finished = Signal()
    failed = Signal(str)

    def __init__(self, clear_link, dy_downloader, bili_downloader, mode="video", music_output_name=None):
        super().__init__()
        self.clear_link = clear_link
        self.dy_downloader = dy_downloader
        self.bili_downloader = bili_downloader
        self.mode = mode
        self.music_output_name = music_output_name

    @Slot()
    def run(self):
        redirector = QtStreamRedirector(self.log)
        try:
            with redirect_stdout(redirector), redirect_stderr(redirector):
                if "douyin" in self.clear_link:
                    print(f"识别平台：抖音\n链接：{self.clear_link}")
                    if self.mode == "music":
                        print("抖音暂不支持音乐下载模式，将下载视频。")
                    self.dy_downloader.download(self.clear_link)
                elif "bilibili" in self.clear_link or "b23" in self.clear_link:
                    print(f"识别平台：B站\n链接：{self.clear_link}")
                    if self.mode == "music":
                        BilibiliMusicDownloader().download_by_url(self.clear_link, output_name=self.music_output_name)
                    else:
                        self.bili_downloader.download(self.clear_link)
                else:
                    print("暂不支持该链接。")
                    return
                print("\n下载完成。")
            self.finished.emit()
        except Exception as e:
            self.failed.emit(str(e))


class BatchMusicWorker(QObject):
    log = Signal(str)
    finished = Signal()
    failed = Signal(str)

    def __init__(self, lines):
        super().__init__()
        self.lines = lines

    @Slot()
    def run(self):
        redirector = QtStreamRedirector(self.log)
        try:
            with redirect_stdout(redirector), redirect_stderr(redirector):
                downloader = BilibiliMusicDownloader()
                total = len(self.lines)
                for i, output_name in enumerate(self.lines, 1):
                    print(f"\n======== 【{i}/{total}】{output_name} ========")
                    videos = bilibili_search(output_name)
                    if not videos:
                        print(f"未搜索到「{output_name}」的结果，跳过。")
                        continue
                    time.sleep(2)  # 搜索与下载之间延时，避免请求过快
                    bvid = videos[0]['bvid']
                    url = f"https://www.bilibili.com/video/{bvid}"
                    print(f"正在下载：{url}")
                    downloader.download_by_url(url, output_name=output_name)
                    if i < total:
                        print("等待 3 秒后继续下一首...")
                        time.sleep(3)  # 每首之间延时，避免被B站限流
                print(f"\n批量下载完成！")
            self.finished.emit()
        except Exception as e:
            self.failed.emit(str(e))


class VideoCrawlerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("视频下载工具")
        self.resize(760, 520)
        self.setMinimumSize(680, 460)

        self.dy_downloader = DouyinDownloader()
        self.bili_downloader = BilibiliDownloader()

        self._thread = None
        self._worker = None
        self._batch_thread = None
        self._batch_worker = None
        self._build_widgets()

    def _build_widgets(self):
        central = QWidget()
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        mode_layout = QHBoxLayout()
        mode_layout.setContentsMargins(0, 0, 0, 0)
        mode_layout.addWidget(QLabel("下载模式："))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["视频下载", "音乐下载"])
        self.mode_combo.setToolTip("B站支持视频/音乐下载，抖音仅支持视频下载")
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        mode_layout.addWidget(self.mode_combo)
        mode_layout.addSpacing(12)
        self.keyword_name_cb = QCheckBox("用搜索关键词命名")
        self.keyword_name_cb.setChecked(False)
        mode_layout.addWidget(self.keyword_name_cb)
        self.default_first_cb = QCheckBox("默认下载序号1")
        self.default_first_cb.setChecked(False)
        mode_layout.addWidget(self.default_first_cb)
        mode_layout.addSpacing(8)
        self.batch_btn = QPushButton("导入TXT批量下载")
        self.batch_btn.clicked.connect(self.start_batch_download)
        mode_layout.addWidget(self.batch_btn)
        mode_layout.addStretch()
        root_layout.addLayout(mode_layout)
        self._refresh_music_options()

        top_layout = QHBoxLayout()
        self.url_label = QLabel("视频链接：")
        top_layout.addWidget(self.url_label)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("输入抖音/B站链接")
        top_layout.addWidget(self.url_input, 1)

        self.download_btn = QPushButton("开始下载")
        self.download_btn.clicked.connect(self.start_download)
        self.url_input.returnPressed.connect(self.start_download)
        top_layout.addWidget(self.download_btn)

        self.open_dir_btn = QPushButton("打开下载目录")
        self.open_dir_btn.clicked.connect(self.open_download_dir)
        top_layout.addWidget(self.open_dir_btn)

        root_layout.addLayout(top_layout)

        tips_text = (
            "支持链接：抖音分享链接 / B站视频链接 / b23 短链\n"
            "提示：B站下载需本机已安装 ffmpeg，抖音下载需 DrissionPage 浏览器环境可用。"
        )
        tips = QLabel(tips_text)
        tips.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        tips.setStyleSheet("color: #555;")
        root_layout.addWidget(tips)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        root_layout.addWidget(self.log_box, 1)
        self.setCentralWidget(central)
        self._append_log("GUI已启动，请输入视频链接。\n")

    def _on_mode_changed(self):
        self._refresh_music_options()
        if self.mode_combo.currentText() == "音乐下载":
            self.url_label.setText("搜索关键词：")
            self.url_input.setPlaceholderText("输入B站搜索关键词")
        else:
            self.url_label.setText("视频链接：")
            self.url_input.setPlaceholderText("输入抖音/B站链接")

    def _refresh_music_options(self):
        is_music = self.mode_combo.currentText() == "音乐下载"
        self.keyword_name_cb.setVisible(is_music)
        self.default_first_cb.setVisible(is_music)
        self.batch_btn.setVisible(is_music)

    def _append_log(self, text):
        self.log_box.moveCursor(QTextCursor.End)
        self.log_box.insertPlainText(text)
        self.log_box.moveCursor(QTextCursor.End)

    def _set_running(self, running: bool):
        self.download_btn.setDisabled(running)
        self.open_dir_btn.setDisabled(running)
        self.batch_btn.setDisabled(running)

    def _notify_success(self):
        QApplication.beep()
        QMessageBox.information(self, "完成", "下载任务已完成。")

    def open_download_dir(self):
        is_music = self.mode_combo.currentText() == "音乐下载"
        target = "music" if is_music else "video"
        if not os.path.isdir(target):
            target = "."
        abs_path = os.path.abspath(target)
        opened = QDesktopServices.openUrl(QUrl.fromLocalFile(abs_path))
        if not opened:
            QMessageBox.warning(self, "打开失败", f"无法打开目录：{abs_path}")

    @Slot()
    def _on_download_finished(self):
        self._set_running(False)
        self._notify_success()

    @Slot(str)
    def _on_download_failed(self, error_text):
        self._set_running(False)
        QMessageBox.critical(self, "下载失败", error_text)
        self._append_log(f"\n下载失败：{error_text}\n")

    @Slot()
    def _on_batch_finished(self):
        self._set_running(False)
        QApplication.beep()
        QMessageBox.information(self, "完成", "批量下载任务已完成。")

    @Slot(str)
    def _on_batch_failed(self, error_text):
        self._set_running(False)
        QMessageBox.critical(self, "批量下载失败", error_text)
        self._append_log(f"\n批量下载失败：{error_text}\n")

    def start_batch_download(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择TXT文件", "", "文本文件 (*.txt);;所有文件 (*)"
        )
        if not file_path:
            return

        lines = []
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    lines.append(line)

        if not lines:
            QMessageBox.warning(self, "提示", "文件中没有有效内容。")
            return

        self._append_log(f"\n===== 批量下载开始，共 {len(lines)} 条 =====\n")
        self._set_running(True)

        self._batch_thread = QThread()
        self._batch_worker = BatchMusicWorker(lines)
        self._batch_worker.moveToThread(self._batch_thread)

        self._batch_thread.started.connect(self._batch_worker.run)
        self._batch_worker.log.connect(self._append_log)
        self._batch_worker.finished.connect(self._batch_thread.quit)
        self._batch_worker.finished.connect(self._on_batch_finished)
        self._batch_worker.failed.connect(self._batch_thread.quit)
        self._batch_worker.failed.connect(self._on_batch_failed)

        self._batch_thread.finished.connect(self._batch_thread.deleteLater)
        self._batch_thread.start()

    def _start_worker(self, clear_link, mode, music_output_name=None):
        self._thread = QThread()
        self._worker = DownloadWorker(
            clear_link=clear_link,
            dy_downloader=self.dy_downloader,
            bili_downloader=self.bili_downloader,
            mode=mode,
            music_output_name=music_output_name,
        )
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.log.connect(self._append_log)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._on_download_finished)
        self._worker.failed.connect(self._thread.quit)
        self._worker.failed.connect(self._on_download_failed)

        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def start_download(self):
        input_text = self.url_input.text().strip()
        if not input_text:
            QMessageBox.warning(self, "提示", "请先输入内容。")
            return

        mode = "music" if self.mode_combo.currentText() == "音乐下载" else "video"

        if mode == "music":
            self._append_log(f"\n正在搜索：{input_text}\n")
            videos = bilibili_search(input_text)
            if not videos:
                QMessageBox.warning(self, "提示", "未搜索到相关视频。")
                return

            r_url = []
            result_count = min(len(videos), 10)
            for i, video in enumerate(videos[:result_count], 1):
                clean_title = clean_html(video["title"])
                self.log_box.moveCursor(QTextCursor.End)
                self.log_box.insertHtml(
                    f'【{i}】{html.escape(clean_title)}&nbsp;&nbsp;'
                    f'<span style="color:#E53935">时长：{video["duration"]}</span>&nbsp;&nbsp;'
                    f'<span style="color:#F9A825">喜欢：{video["favorites"]}</span>&nbsp;&nbsp;'
                    f'<span style="color:#43A047">播放量：{video["play"]}</span>&nbsp;&nbsp;'
                    f'<span style="color:#1E88E5">UP主：{video["author"]}</span><br>'
                )
                self.log_box.moveCursor(QTextCursor.End)
                r_url.append(f"https://www.bilibili.com/video/{video['bvid']}")

            if self.default_first_cb.isChecked():
                selected_url = r_url[0]
            else:
                items = [str(i) for i in range(1, result_count + 1)]
                order, ok = QInputDialog.getItem(
                    self, "选择下载", "请选择要下载的序号：", items, 0, False
                )
                if not ok:
                    return
                selected_url = r_url[int(order) - 1]

            output_name = input_text if self.keyword_name_cb.isChecked() else None

            msg = f"\n开始下载音乐：{selected_url}\n"
            if output_name:
                msg += f"（文件名：{output_name}）\n"
            self._append_log(msg)
            self._set_running(True)
            self._start_worker(selected_url, mode, music_output_name=output_name)
        else:
            clear_link = link_clear(input_text)
            if not clear_link:
                QMessageBox.warning(self, "提示", "未识别到抖音/B站链接，请检查输入内容。")
                return

            self._append_log(f"\n开始任务（视频下载）：{clear_link}\n")
            self._set_running(True)
            self._start_worker(clear_link, mode)

    def run(self):
        self.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = VideoCrawlerGUI()
    win.run()
    sys.exit(app.exec())
