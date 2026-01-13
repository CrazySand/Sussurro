from components.login_dialog import LoginDialog
from components.chat_window import ChatWindow
from utils import app_signals
import sys
import asyncio
from PyQt5 import QtWidgets
from qasync import QEventLoop


class ApplicationManager:

    def __init__(self, app):
        self.app = app
        self.login_dialog = None
        self.main_window = None

    def start(self):
        # 创建并显示登录对话框
        self.login_dialog = LoginDialog()
        # 设置登录成功后的回调函数
        app_signals.login_success.connect(self.on_login_success)
        self.login_dialog.show()

    def on_login_success(self, token: str, nickname: str, user_id: str, friends_info: dict = {}):
        # 登录成功后，隐藏登录对话框，显示主窗口
        if self.login_dialog:
            self.login_dialog.hide()
            # 内存管理和资源释放
            self.login_dialog = None

        self.main_window = ChatWindow(token, nickname, user_id, friends_info)
        self.main_window.show()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")

    # 将 qasync 的事件循环作为当前 asyncio loop，这样 asyncio.create_task 调度的协程会被运行
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    # 创建应用管理器
    manager = ApplicationManager(app)
    manager.start()

    # 进入事件循环（Qt 与 asyncio 协作）
    with loop:
        loop.run_forever()
