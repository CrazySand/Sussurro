import re
from api.user import login, signup
from api.base import client
from utils import app_signals
import asyncio
from PyQt5 import QtWidgets, QtCore


class LoginDialog(QtWidgets.QDialog):
    """登录和注册"""

    def __init__(self):
        """初始化登录对话框"""
        super().__init__()
        self.setWindowTitle("轻语 — 登录 / 注册")
        self.setFixedSize(460, 420)  # 固定对话框大小，确保UI一致性
        self.mode = "login"  # 当前操作模式："login"(登录) 或 "register"(注册)
        self._build_ui()  # 构建用户界面
        # 禁用上下文帮助按钮，简化界面
        self.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)

    def _build_ui(self):
        """构建对话框的用户界面"""
        # 获取并应用所有UI组件所需的样式
        styles = self._get_styles()
        self.setStyleSheet("\n".join(styles['dialog_styles']))

        # 创建主垂直布局，设置合适的边距以增强视觉效果
        main = QtWidgets.QVBoxLayout(self)
        main.setContentsMargins(20, 16, 20, 16)

        # 创建标题和副标题
        title = QtWidgets.QLabel("轻语")  # 应用名称
        title.setObjectName("title")  # 设置对象名用于样式应用
        subtitle = QtWidgets.QLabel("温柔的轻声低语，简单的聊天体验")  # 应用标语
        subtitle.setStyleSheet(styles['subtitle_style'])  # 应用副标题样式
        main.addWidget(title)
        main.addWidget(subtitle)
        main.addSpacing(12)

        # 创建卡片式容器，将表单元素封装在一个视觉上独立的区域
        card = QtWidgets.QFrame()
        card.setFrameShape(QtWidgets.QFrame.Box)  # 启用边框以区分卡片区域
        card.setStyleSheet(styles['card_style'])  # 应用卡片特定样式，实现半透明效果

        # 创建卡片内部布局
        card_layout = QtWidgets.QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)

        # 创建输入框组件
        self.user_edit = QtWidgets.QLineEdit()  # 用户名输入框
        self.user_edit.setPlaceholderText("用户名")  # 设置占位提示文本

        self.pw_edit = QtWidgets.QLineEdit()  # 密码输入框
        self.pw_edit.setPlaceholderText("密码")  # 设置占位提示文本
        self.pw_edit.setEchoMode(QtWidgets.QLineEdit.Password)  # 设置为密码输入模式

        self.pw_confirm = QtWidgets.QLineEdit()  # 确认密码输入框（仅注册时可见）
        self.pw_confirm.setPlaceholderText("确认密码")  # 设置占位提示文本
        self.pw_confirm.setEchoMode(QtWidgets.QLineEdit.Password)  # 设置为密码输入模式

        # 统一应用输入框样式，确保界面一致性
        self.user_edit.setStyleSheet(styles['input_style'])
        self.pw_edit.setStyleSheet(styles['input_style'])
        self.pw_confirm.setStyleSheet(styles['input_style'])

        card_layout.addWidget(self.user_edit)
        card_layout.addSpacing(8)
        card_layout.addWidget(self.pw_edit)
        card_layout.addSpacing(8)
        card_layout.addWidget(self.pw_confirm)

        row = QtWidgets.QHBoxLayout()
        # 创建确认按钮（主按钮）
        self.confirm_btn = QtWidgets.QPushButton("登录")  # 默认显示"登录"
        self.confirm_btn.setObjectName("primary")  # 设置对象名用于样式应用
        self.confirm_btn.setStyleSheet(styles['primary_btn_style'])  # 应用主按钮样式
        self.confirm_btn.clicked.connect(
            lambda: asyncio.create_task(self.on_confirm()))
        row.addWidget(self.confirm_btn)
        # 分隔确认按钮和切换按钮
        row.addStretch()
        # 创建模式切换按钮（链接按钮）
        self.switch_btn = QtWidgets.QPushButton("去注册")  # 默认显示"去注册"
        self.switch_btn.setObjectName("link")  # 设置对象名用于样式应用
        self.switch_btn.setStyleSheet(styles['link_btn_style'])  # 应用链接按钮样式
        self.switch_btn.clicked.connect(self.toggle_mode)  # 连接点击信号到模式切换函数
        row.addWidget(self.switch_btn)

        card_layout.addSpacing(6)
        card_layout.addLayout(row)

        main.addWidget(card)
        main.addStretch()

        foot = QtWidgets.QLabel("轻语 · 让聊天更轻松")
        foot.setStyleSheet(styles['foot_style'])
        foot.setAlignment(QtCore.Qt.AlignCenter)
        main.addWidget(foot)
        self.update_ui()

    def _get_styles(self) -> dict:
        """
        集中定义并返回所有UI组件的样式

        Returns:
            dict: 包含所有样式定义的字典，键为样式名称，值为样式字符串
        """
        # 定义所有样式为局部变量

        # 对话框背景样式
        dialog_bg = """
            QDialog { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                        stop:0 #f7fbff, stop:1 #eef6ff); }
        """

        # 文本样式
        title_style = "QLabel#title { font-size:24px; font-weight:700; color:#2b6cb0; }"
        subtitle_style = "QLabel { color:#7a8aa6; }"
        tip_style = "QLabel#tip { color:#7a8aa6; font-size:12px; }"
        foot_style = "color:#a0b0c8; font-size:11px;"

        # 输入框样式
        input_style = "QLineEdit { background:white; border:1px solid #cfdff5; padding:8px; border-radius:6px; }"

        # 按钮样式
        primary_btn_style = "QPushButton#primary { background:#2b6cb0; color:white; padding:8px 14px; border-radius:6px; }"
        link_btn_style = "QPushButton#link { background:transparent; color:#2b6cb0; border:none; }"

        # 容器样式
        card_style = "QFrame { background: rgba(255,255,255,0.95); border-radius:10px; border:1px solid #e6eefc; }"

        # 对话框级样式表（需要应用到整个对话框的样式）
        dialog_styles = [
            dialog_bg,
            title_style,
            input_style,
            primary_btn_style,
            link_btn_style,
            tip_style,
        ]

        # 返回所有样式的字典
        return {
            'dialog_styles': dialog_styles,
            'title_style': title_style,
            'subtitle_style': subtitle_style,
            'input_style': input_style,
            'primary_btn_style': primary_btn_style,
            'link_btn_style': link_btn_style,
            'tip_style': tip_style,
            'foot_style': foot_style,
            'card_style': card_style
        }

    def toggle_mode(self):
        """切换登录与注册模式"""
        # 切换当前操作模式标志
        self.mode = "register" if self.mode == "login" else "login"
        # 重置用户输入，防止信息泄露和错误提交
        self.clear_inputs()
        # 根据新模式更新界面元素状态
        self.update_ui()

    def update_ui(self):
        """据当前模式动态更新UI组件状态"""
        if self.mode == "login":
            # 登录模式：隐藏确认密码框，调整按钮文字为登录相关
            self.pw_confirm.hide()
            self.confirm_btn.setText("登录")
            self.switch_btn.setText("去注册")
        else:
            # 注册模式：显示确认密码框，调整按钮文字为注册相关
            self.pw_confirm.show()
            self.confirm_btn.setText("注册")
            self.switch_btn.setText("去登录")

    def clear_inputs(self):
        """清空所有输入框内容"""
        self.user_edit.clear()
        self.pw_edit.clear()
        self.pw_confirm.clear()

    async def on_confirm(self):
        """处理确认按钮点击事件"""
        if self.mode == "login":
            username = self.user_edit.text()
            password = self.pw_edit.text()

            if (not username.strip()) or (not password.strip()):
                QtWidgets.QMessageBox.warning(
                    self, "警告", "用户名和密码不能为空")
                return

            result = await login(username, password)
            if result['code'] == 42200:
                QtWidgets.QMessageBox.warning(
                    self, "警告", '用户名或密码格式不正确')
                return
            if result['code'] != 20000:
                QtWidgets.QMessageBox.critical(
                    self, "错误", result['message'])
                return

            data = result['data']
            # 登录成功，发射信号通知主程序
            app_signals.login_success.emit(
                data['access_token'],  # 访问令牌
                data['nickname'],  # 用户昵称
                data['user_id'],    # 用户ID
                data['friends_info'],  # 好友信息
            )
            client.update_auth_token(data['access_token'])
        else:
            username = self.user_edit.text()
            password = self.pw_edit.text()
            confirm = self.pw_confirm.text()

            if (not username.strip()) or (not password.strip()):
                QtWidgets.QMessageBox.warning(
                    self, "警告", "用户名和密码不能为空")
                return
            if password != confirm:
                QtWidgets.QMessageBox.warning(
                    self, "警告", "两次输入的密码不一致")
                return

            result = await signup(username, password)
            if result['code'] == 42200:
                QtWidgets.QMessageBox.warning(
                    self, "警告", '用户名只能包含文字、字母、数字和下划线，且长度在6到20个字符之间\n密码只能包含字母、数字和特殊字符，且长度在6到20个字符之间')
                return
            if result['code'] != 20000:
                QtWidgets.QMessageBox.critical(
                    self, "错误", result['message'])
                return
            QtWidgets.QMessageBox.information(
                self, "成功", "注册成功，请登录")

            # 清空输入框并切换回登录模式
            self.clear_inputs()
            self.toggle_mode()
