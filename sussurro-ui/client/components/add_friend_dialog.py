from api.user import add_friend
from utils import app_signals
import asyncio
from PyQt5 import QtWidgets, QtCore


class AddFriendDialog(QtWidgets.QDialog):
    """添加好友对话框"""

    def __init__(self):
        super().__init__()

        self.setWindowFlags(self.windowFlags() & ~
                            QtCore.Qt.WindowContextHelpButtonHint)
        self.setWindowTitle("添加好友")
        self.setMinimumWidth(300)
        self.setModal(True)

        # 创建布局
        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)

        label = QtWidgets.QLabel("请输入好友 UUID：")
        layout.addWidget(label)

        # 创建输入框
        self.friend_id_input = QtWidgets.QLineEdit()
        self.friend_id_input.setPlaceholderText("好友的 UUID 或 ID")
        self.friend_id_input.setMaxLength(100)  # 限制最大长度
        layout.addWidget(self.friend_id_input)

        # 创建按钮区域
        btn_layout = QtWidgets.QHBoxLayout()
        btn_layout.addStretch()
        self.confirm_btn = QtWidgets.QPushButton("确认")
        self.confirm_btn.setMinimumWidth(80)
        btn_layout.addWidget(self.confirm_btn)
        layout.addLayout(btn_layout)

        self.confirm_btn.clicked.connect(
            lambda: asyncio.create_task(self.on_confirm()))

    async def on_confirm(self):
        friend_id = self.friend_id_input.text().strip()
        if not friend_id:
            QtWidgets.QMessageBox.warning(
                self, "警告", "请输入好友 ID")
            return

        result = await add_friend(friend_id)
        if result['code'] == 42200:
            QtWidgets.QMessageBox.warning(
                self, "警告", '好友 ID 格式不正确')
            return
        if result['code'] != 20000:
            QtWidgets.QMessageBox.critical(
                self, "错误", result['message'])
            return

        self.accept()
        QtWidgets.QMessageBox.information(
            self, "成功", "添加好友成功")
        app_signals.friend_list_updated.emit()

def show():
    """显示对话框"""
    dialog = AddFriendDialog()
    dialog.exec_()
