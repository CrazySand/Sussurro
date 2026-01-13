from PyQt5 import QtWidgets, QtCore


class SendTextEdit(QtWidgets.QTextEdit):
    """
    自定义文本编辑框类，支持特殊按键处理

    功能:
    - Shift+Enter 插入换行
    - Enter 触发发送信号
    - 禁用富文本编辑，确保消息格式统一
    """

    sendRequested = QtCore.pyqtSignal()  # 发送请求信号

    def __init__(self, *args, **kwargs):
        """初始化自定义文本编辑框"""
        super().__init__(*args, **kwargs)
        self.setAcceptRichText(False)  # 禁用富文本，只接受纯文本

    def keyPressEvent(self, event):
        """
        重写按键事件处理函数

        参数:
            event: 键盘事件对象
        """
        if event.key() in (QtCore.Qt.Key_Return, QtCore.Qt.Key_Enter):
            if event.modifiers() & QtCore.Qt.ShiftModifier:
                # Shift+Enter 插入换行
                self.insertPlainText("\n")
            else:
                # Enter 发送
                self.sendRequested.emit()
            return
        super().keyPressEvent(event)
