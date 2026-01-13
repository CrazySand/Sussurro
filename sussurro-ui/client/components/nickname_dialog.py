from api.user import update_name
from utils import app_signals
import asyncio
from PyQt5 import QtWidgets, QtCore


class NicknameDialog(QtWidgets.QDialog):
    """昵称修改对话框"""

    def __init__(self):
        super().__init__()

        self.setWindowFlags(self.windowFlags() & ~
                            QtCore.Qt.WindowContextHelpButtonHint)
        self.setWindowTitle("修改昵称")
        self.setMinimumWidth(250)
        self.setModal(True)

        # 创建布局
        layout = QtWidgets.QVBoxLayout(self)
        label = QtWidgets.QLabel("新昵称：")
        layout.addWidget(label)

        # 创建输入框并设置当前昵称
        self.nickname_input = QtWidgets.QLineEdit()
        self.nickname_input.setMaxLength(20)  # 限制最大长度
        layout.addWidget(self.nickname_input)

        # 创建按钮区域
        btn_layout = QtWidgets.QHBoxLayout()
        self.confirm_btn = QtWidgets.QPushButton("确认")
        btn_layout.addWidget(self.confirm_btn)
        layout.addLayout(btn_layout)

        self.confirm_btn.clicked.connect(
            lambda: asyncio.create_task(self.on_confirm()))

    async def on_confirm(self):
        new_nickname = self.nickname_input.text().strip()
        if not new_nickname:
            QtWidgets.QMessageBox.warning(
                self, "警告", "请输入新昵称")
            return

        result = await update_name(new_nickname)
        if result['code'] == 42200:
            QtWidgets.QMessageBox.warning(
                self, "警告", '昵称格式不正确，只能包含文字、字母、数字和下划线，且长度在1到20个字符之间')
            return
        if result['code'] != 20000:
            QtWidgets.QMessageBox.critical(
                self, "错误", result['message'])
            return
        self.accept()
        QtWidgets.QMessageBox.information(
            self, "成功", "昵称修改成功")
        # 发射昵称更新信号
        app_signals.nickname_updated.emit(new_nickname)


def show():
    """显示对话框"""
    dialog = NicknameDialog()
    dialog.exec_()
