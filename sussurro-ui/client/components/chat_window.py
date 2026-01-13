from components.send_text_edit import SendTextEdit
from components.nickname_dialog import show as show_nickname_dialog
from components.add_friend_dialog import show as show_add_friend_dialog
from config import BUBBLE_RATIO, MIN_BUBBLE_WIDTH, MESSAGE_PREVIEW_MAX_LEN
from utils import color_for_name, app_signals
from api.chat import WSClient, get_history_messages
from api.user import me, delete_friend
from collections import defaultdict
import asyncio
from PyQt5 import QtWidgets, QtCore, QtGui


class ChatWindow(QtWidgets.QMainWindow):
    """聊天窗口主类"""

    def __init__(self, token: str, nickname: str, user_id: str, friends_info: dict):
        """
        初始化聊天窗口

        Args:
            nickname (str): 用户昵称
            user_id (str): 用户唯一标识
            friends_info (dict): 好友信息字典，键为好友昵称，值为好友ID
        """
        super().__init__()
        self.setWindowTitle(f"轻语 - {nickname}")
        self.resize(1000, 600)

        self.ws_client = WSClient(token)

        async def _():
            try:
                await self.ws_client.connect()
                await self.ws_client.receive_messages_forever()
            except Exception as e:
                QtWidgets.QMessageBox.critical(
                    None, "错误", f"与服务器的通信出现异常")
                self.close()
        asyncio.create_task(_())

        # 用户基本信息
        self.nickname = nickname
        self.user_id = user_id
        # 联系人列表，存储好友信息和消息
        self.contact_id_to_nickname = friends_info  # id -> nickname
        self.messages = defaultdict(list)  # id -> [message]

        async def load_chat_history():
            result = await get_history_messages()
            if result['code'] != 20000:
                QtWidgets.QMessageBox.critical(
                    None, "错误", '获取聊天记录失败')
                self.close()
            for contact_id, msgs in result['data'].items():
                self.messages[contact_id] = msgs
        asyncio.create_task(load_chat_history())

        self.current_contact_id = None  # 当前选中的联系人ID

        app_signals.nickname_updated.connect(self.on_nickname_updated)
        app_signals.friend_list_updated.connect(
            lambda: asyncio.create_task(self.on_friend_list_updated()))
        app_signals.chat_message_updated.connect(self.on_chat_message_updated)

        # 构建UI和应用样式
        self._build_ui()
        styles = self._get_styles()
        self.setStyleSheet("\n".join(styles['window_styles']))

    # ----------------------------------------- UI创建

    def _get_styles(self) -> dict:
        """集中定义并返回所有UI组件的样式表

        Returns:
            dict: 包含所有样式定义的字典，键为样式名称，值为样式字符串
        """
        # 定义所有样式为局部变量

        # 基础样式
        widget_font_style = '''QWidget { font-family: "Segoe UI","Microsoft YaHei",Arial; font-size:12px; }'''
        main_bg = '''QMainWindow { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #f8fbff, stop:1 #eef6ff); }'''

        # 输入框样式
        input_style = '''QLineEdit { background: white; border:1px solid #dbeafc; padding:6px; border-radius:6px; }'''
        input_focus_style = '''QLineEdit:focus { border:1px solid #9fcfff; }'''

        # 按钮样式
        base_btn_style = '''
        QPushButton {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffffff, stop:1 #f2f7ff);
            border: 1px solid #cfe6ff;
            color: #2b6cb0;
            padding:6px 10px;
            border-radius:4px;
        }'''
        btn_hover_style = '''
        QPushButton:hover {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #f6fbff, stop:1 #e8f3ff);
            border: 1px solid #9fcfff;
            color: #1f5ea0;
        }'''
        btn_pressed_style = '''
        QPushButton:pressed {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #e6f0ff, stop:1 #cfe6ff);
            padding-top:7px; /* 按下的轻微位移感 */
        }'''

        # 主操作按钮样式
        primary_btn_style = '''
        QPushButton#primary {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #2f79c8, stop:1 #235f9e);
            color: white;
            border: 1px solid #1e4f85;
            font-weight:600;
            border-radius:4px;
        }'''
        primary_btn_hover_style = '''
        QPushButton#primary:hover {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #3b88d6, stop:1 #224f82);
        }'''
        primary_btn_pressed_style = '''
        QPushButton#primary:pressed {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #275f9e, stop:1 #1b456f);
            padding-top:7px;
        }'''

        # 链接类按钮样式
        link_btn_style = '''
        QPushButton#link {
            background: transparent;
            border: none;
            color: #2b6cb0;
            padding:4px 6px;
        }'''
        link_btn_hover_style = '''
        QPushButton#link:hover {
            text-decoration: underline;
            color: #1f5ea0;
        }'''
        link_btn_pressed_style = '''QPushButton#link:pressed { color: #18486a; }'''

        # 框架样式
        meframe_style = '''
        QFrame#meframe {
            background: white;
            border: 1px solid #cfe6ff;
            border-radius: 8px;
            padding: 6px;
        }'''
        leftcard_style = '''
        QFrame#leftCard {
            background: rgba(255,255,255,0.95);
            border: 1px solid #cfe6ff;
            border-radius: 10px;
            padding: 6px;
        }'''

        # 列表样式
        listwidget_style = '''QListWidget { background: transparent; border: none; }'''
        contactslist_hover_style = '''QListWidget#contactsList::item:hover { background: rgba(38,120,215,0.08); }'''
        contactslist_selected_style = '''QListWidget#contactsList::item:selected { background: rgba(38,120,215,0.12); }'''
        msglist_hover_style = '''QListWidget#msgList::item:hover { background: transparent; }'''
        msglist_selected_style = '''QListWidget#msgList::item:selected { background: transparent; }'''

        # 滚动条样式
        scrollbar_style = '''
        QListWidget#msgList QScrollBar:vertical {
            background: transparent;
            width: 10px;
            margin: 0px 2px 0px 2px;
            border-radius: 6px;
        }'''
        scrollbar_sub_line_style = '''
        QListWidget#msgList QScrollBar::sub-line:vertical,
        QListWidget#msgList QScrollBar::add-line:vertical {
            height: 0px;
            subcontrol-origin: margin;
        }'''
        scrollbar_arrow_style = '''
        QListWidget#msgList QScrollBar::up-arrow:vertical,
        QListWidget#msgList QScrollBar::down-arrow:vertical {
            width: 0;
            height: 0;
        }'''
        scrollbar_handle_style = '''
        QListWidget#msgList QScrollBar::handle:vertical {
            background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #cfe6ff, stop:1 #9fcfff);
            min-height: 30px; border-radius: 6px;
        }'''

        # 消息气泡样式
        bubble_style = '''QLabel#bubble { font-size: 15px; }'''

        # 自定义输入框样式
        input_edit_style = '''
        QTextEdit#inputEdit {
            background: white;
            border: 1px solid #dbeafc;
            padding: 6px;
            border-radius: 6px;
            font-size: 12px;
        }'''
        input_edit_focus_style = '''QTextEdit#inputEdit:focus { border: 1px solid #9fcfff; }'''
        input_edit_scrollbar_style = '''QTextEdit#inputEdit QScrollBar { width:0px; height:0px; }'''

        # 窗口级样式表（需要应用到整个窗口的样式）
        window_styles = [
            widget_font_style,
            main_bg,
            input_style,
            input_focus_style,
            base_btn_style,
            btn_hover_style,
            btn_pressed_style,
            primary_btn_style,
            primary_btn_hover_style,
            primary_btn_pressed_style,
            link_btn_style,
            link_btn_hover_style,
            link_btn_pressed_style,
            meframe_style,
            leftcard_style,
            listwidget_style,
            contactslist_hover_style,
            contactslist_selected_style,
            msglist_hover_style,
            msglist_selected_style,
            scrollbar_style,
            scrollbar_sub_line_style,
            scrollbar_arrow_style,
            scrollbar_handle_style,
            bubble_style,
            input_edit_style,
            input_edit_focus_style,
            input_edit_scrollbar_style,
        ]

        # 返回所有样式的字典
        return {
            'window_styles': window_styles,
            'widget_font_style': widget_font_style,
            'main_bg': main_bg,
            'input_style': input_style,
            'input_focus_style': input_focus_style,
            'base_btn_style': base_btn_style,
            'btn_hover_style': btn_hover_style,
            'btn_pressed_style': btn_pressed_style,
            'primary_btn_style': primary_btn_style,
            'primary_btn_hover_style': primary_btn_hover_style,
            'primary_btn_pressed_style': primary_btn_pressed_style,
            'link_btn_style': link_btn_style,
            'link_btn_hover_style': link_btn_hover_style,
            'link_btn_pressed_style': link_btn_pressed_style,
            'meframe_style': meframe_style,
            'leftcard_style': leftcard_style,
            'listwidget_style': listwidget_style,
            'contactslist_hover_style': contactslist_hover_style,
            'contactslist_selected_style': contactslist_selected_style,
            'msglist_hover_style': msglist_hover_style,
            'msglist_selected_style': msglist_selected_style,
            'scrollbar_style': scrollbar_style,
            'scrollbar_sub_line_style': scrollbar_sub_line_style,
            'scrollbar_arrow_style': scrollbar_arrow_style,
            'scrollbar_handle_style': scrollbar_handle_style,
            'bubble_style': bubble_style,
            'input_edit_style': input_edit_style,
            'input_edit_focus_style': input_edit_focus_style,
            'input_edit_scrollbar_style': input_edit_scrollbar_style,
        }

    def _build_ui(self):
        """构建整个用户界面"""
        # 创建中心部件和主布局
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        hl = QtWidgets.QHBoxLayout(central)
        hl.setContentsMargins(8, 8, 8, 8)

        # 左侧（联系人 + 我的信息卡片）
        left = QtWidgets.QWidget()
        left_v = QtWidgets.QVBoxLayout(left)
        left_v.setSpacing(8)
        top_row = QtWidgets.QHBoxLayout()
        self.mode_btn = QtWidgets.QPushButton('私聊')
        self.mode_btn.setFixedSize(64, 28)
        self.mode_btn.setFocusPolicy(QtCore.Qt.NoFocus)
        self.mode_btn.clicked.connect(lambda: QtWidgets.QMessageBox.information(
            None, "提示", "群聊功能暂未开放"))
        top_row.addWidget(self.mode_btn)

        self.search_edit = QtWidgets.QLineEdit()
        self.search_edit.setPlaceholderText("搜索联系人")
        # 使搜索框高度与左右按钮一致，并横向可伸缩
        self.search_edit.setFixedHeight(28)
        self.search_edit.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed
        )
        top_row.addWidget(self.search_edit, 1)

        add_btn = QtWidgets.QPushButton("＋")
        add_btn.setFixedSize(30, 28)
        add_btn.setFocusPolicy(QtCore.Qt.NoFocus)
        add_btn.clicked.connect(show_add_friend_dialog)
        top_row.addWidget(add_btn)
        left_v.addLayout(top_row)

        # 我的信息卡片（移到左侧，包含头像、名字与 UUID）
        me_frame = QtWidgets.QFrame(objectName="meframe")
        me_h = QtWidgets.QHBoxLayout(me_frame)
        me_h.setContentsMargins(10, 8, 10, 8)
        self.me_avatar = QtWidgets.QLabel(self.nickname[:2])
        self.me_avatar.setFixedSize(40, 40)
        self.me_avatar.setAlignment(QtCore.Qt.AlignCenter)
        self.me_avatar.setStyleSheet(
            f"border-radius:20px;background:{color_for_name(self.nickname)};color:white;font-weight:700;"
        )
        me_h.addWidget(self.me_avatar)

        name_v = QtWidgets.QVBoxLayout()
        self.nickname_label = QtWidgets.QLabel(self.nickname)
        self.nickname_label.setStyleSheet("font-weight:700;")
        # 设置昵称标签可点击
        self.nickname_label.setCursor(
            QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.nickname_label.mousePressEvent = lambda e: show_nickname_dialog()
        self.user_id_lbl = QtWidgets.QLabel(self.user_id)
        self.user_id_lbl.setStyleSheet("color:gray; font-size:11px;")
        # 点击复制 UUID
        self.user_id_lbl.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.user_id_lbl.mousePressEvent = lambda e: self.copy_my_id()
        name_v.addWidget(self.nickname_label)
        name_v.addWidget(self.user_id_lbl)
        me_h.addLayout(name_v)
        me_h.addStretch()
        left_v.addWidget(me_frame)

        left_card = QtWidgets.QFrame()
        left_card.setObjectName("leftCard")  # 用于样式：蓝色圆角边框
        left_card.setFrameShape(QtWidgets.QFrame.StyledPanel)
        left_card.setMinimumWidth(280)
        left_card_layout = QtWidgets.QVBoxLayout(left_card)
        left_card_layout.setContentsMargins(6, 6, 6, 6)
        self.contacts_list = QtWidgets.QListWidget()
        self.contacts_list.setObjectName(
            "contactsList")  # for hover/selected styling
        self.contacts_list.setSpacing(6)
        left_card_layout.addWidget(self.contacts_list)
        left_v.addWidget(left_card)

        hl.addWidget(left)

        # 右侧（聊天）
        right = QtWidgets.QWidget()
        right_v = QtWidgets.QVBoxLayout(right)
        right_v.setSpacing(8)

        # header title
        header = QtWidgets.QLabel(
            "未选择联系人", objectName="headerTitle"
        )
        right_v.addWidget(header)
        self.chat_header = header

        # 消息区域（使用 QListWidget + 自定义 item widget 显示气泡）
        msg_card = QtWidgets.QFrame()
        msg_card_layout = QtWidgets.QVBoxLayout(msg_card)
        msg_card_layout.setContentsMargins(6, 6, 6, 6)
        self.msg_list = QtWidgets.QListWidget()
        self.msg_list.setObjectName("msgList")  # 添加 objectName，供样式选择器使用
        self.msg_list.setSpacing(6)
        # 取消项选择与焦点，这样点击消息时不会有选中/蓝底视觉
        self.msg_list.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        self.msg_list.setFocusPolicy(QtCore.Qt.NoFocus)
        self.msg_list.setVerticalScrollMode(
            QtWidgets.QAbstractItemView.ScrollPerPixel)
        msg_card_layout.addWidget(self.msg_list)
        right_v.addWidget(msg_card, 1)

        # 输入区（自定义高度：文本框与按钮分别设置）
        input_row = QtWidgets.QHBoxLayout()
        # 可按需调整这三个高度
        text_h = 60  # 文本编辑区高度（像素）
        emo_h = 40  # 表情按钮高度/宽度（像素）
        send_h = 40  # 发送按钮高度（像素）

        self.input_edit = SendTextEdit()
        self.input_edit.setObjectName("inputEdit")
        self.input_edit.setPlaceholderText("在此输入消息，Shift+Enter 换行，Enter 发送")
        # 固定高度，宽度随布局伸缩
        self.input_edit.setFixedHeight(text_h)
        self.input_edit.setSizePolicy(
            QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed
        )
        # 隐藏滚动条（同时保留滚动功能）
        self.input_edit.setVerticalScrollBarPolicy(
            QtCore.Qt.ScrollBarAlwaysOff)
        self.input_edit.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarAlwaysOff)
        # 输入框样式已在 _apply_styles 中定义，这里不需要额外设置
        input_row.addWidget(self.input_edit, 1)

        # 表情按钮：固定在输入框底部
        emo_btn = QtWidgets.QPushButton("😊")
        emo_btn.setFixedSize(emo_h, emo_h)
        emo_btn.setFocusPolicy(QtCore.Qt.NoFocus)
        input_row.addWidget(emo_btn, 0, QtCore.Qt.AlignBottom)

        # 发送按钮：固定在输入框底部
        send_btn = QtWidgets.QPushButton("发送")
        send_btn.setFixedHeight(send_h)
        send_btn.setFixedWidth(92)
        send_btn.setObjectName("primary")
        input_row.addWidget(send_btn, 0, QtCore.Qt.AlignBottom)

        right_v.addLayout(input_row)
        hl.addWidget(right, 1)

        self.contacts_list.currentItemChanged.connect(self.on_contact_selected)
        # 设置联系人列表右键菜单
        self.contacts_list.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.contacts_list.customContextMenuRequested.connect(
            self.show_contacts_context_menu)
        send_btn.clicked.connect(
            lambda: asyncio.create_task(self.send_message()))
        self.input_edit.sendRequested.connect(
            lambda: asyncio.create_task(self.send_message()))

        self.ui_reset_contacts()  # 初始化联系人
        self.statusBar().showMessage("准备就绪")

    def create_contact_item(self, contact_id: str) -> tuple[QtWidgets.QListWidgetItem, QtWidgets.QWidget]:
        """
        创建联系人列表项

        Args:
            contact_id (str): 联系人ID

        Returns:
            tuple: (QListWidgetItem, QWidget) - 列表项和对应的窗口组件
        """
        # 创建列表项并直接存储联系人ID
        item = QtWidgets.QListWidgetItem()
        name = self.contact_id_to_nickname[contact_id]
        # 使用UserRole存储联系人ID，避免重名问题
        item.setData(QtCore.Qt.UserRole, contact_id)

        # 创建自定义窗口组件
        widget = QtWidgets.QWidget()
        h = QtWidgets.QHBoxLayout(widget)
        h.setContentsMargins(6, 6, 6, 6)
        h.setSpacing(8)

        # 创建头像（显示名称前两个字符）
        avatar = QtWidgets.QLabel(name[:2])
        avatar.setFixedSize(40, 40)
        avatar.setAlignment(QtCore.Qt.AlignCenter)
        avatar.setStyleSheet(
            f"border-radius:20px;background:{color_for_name(name)};color:white;font-weight:700;"
        )
        h.addWidget(avatar)

        # 创建文本信息区域
        v = QtWidgets.QVBoxLayout()
        title = QtWidgets.QLabel(name)
        title.setStyleSheet("font-weight:700;")
        v.addWidget(title)

        # 显示最后一条消息预览
        last = ""
        if (ms := self.messages.get(contact_id)) and ms != []:
            # 获取最后一条消息的content字段
            last = ms[-1]['content']
        sub = QtWidgets.QLabel(last[:MESSAGE_PREVIEW_MAX_LEN])  # 限制预览长度
        sub.setStyleSheet("color:gray; font-size:11px;")
        v.addWidget(sub)
        h.addLayout(v)
        h.addStretch()

        # 删除按钮
        del_btn = QtWidgets.QPushButton("－")
        del_btn.setFixedSize(28, 28)
        del_btn.setFocusPolicy(QtCore.Qt.NoFocus)
        # 连接删除好友信号，使用lambda保存当前的contact_id引用
        del_btn.clicked.connect(lambda _, cid=contact_id: asyncio.create_task(
            self.delete_friend_confirm(cid)))
        h.addWidget(del_btn)

        # 设置列表项大小
        item.setSizeHint(widget.sizeHint())
        return item, widget

    def create_message_bubble(self, text: str, is_me=False) -> QtWidgets.QWidget:
        """
        创建消息气泡组件

        Args:
            text (str): 消息文本
            is_me (bool): 是否是自己发送的消息

        Returns:
            QWidget: 包含消息气泡的窗口组件
        """
        # 创建气泡窗口组件
        w = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(w)
        layout.setContentsMargins(8, 2, 8, 2)

        # 创建消息标签
        label = QtWidgets.QLabel(text)
        label.setWordWrap(True)  # 自动换行
        label.setTextInteractionFlags(
            QtCore.Qt.TextSelectableByMouse)  # 允许文本选择
        label.setContentsMargins(10, 8, 10, 8)
        label.setObjectName("bubble")  # 用于样式选择器控制字体大小

        # 计算并限制最大宽度，基于消息列表可视宽度的比例
        try:
            vw = max(200, self.msg_list.viewport().width())  # 兜底宽度，避免 0
            max_w = int(vw * BUBBLE_RATIO)
            if max_w < MIN_BUBBLE_WIDTH:
                max_w = MIN_BUBBLE_WIDTH
        except Exception:
            max_w = 420
        label.setMaximumWidth(max_w)

        # 设置样式并放置到左右两侧
        if is_me:
            label.setStyleSheet(
                "background:#dff3ff; border-radius:8px; padding:8px;")
            layout.addStretch()
            layout.addWidget(label, 0, QtCore.Qt.AlignRight)
        else:
            label.setStyleSheet(
                "background:#ffffff; border:1px solid #eef6ff; border-radius:8px; padding:8px;"
            )
            layout.addWidget(label, 0, QtCore.Qt.AlignLeft)
            layout.addStretch()
        return w

    # ----------------------------------------- UI与数据重载

    def ui_reset_contacts(self, filter_text=""):
        """重建联系人列表"""
        # 清空现有联系人项
        self.contacts_list.clear()
        for contact_id in self.contact_id_to_nickname.keys():
            # 创建并添加联系人项
            item, widget = self.create_contact_item(contact_id)
            self.contacts_list.addItem(item)
            self.contacts_list.setItemWidget(item, widget)

    def update_single_contact_preview(self, contact_id: str):
        """ 更新单个联系人的消息预览"""
        # 遍历联系人列表找到对应的项
        for i in range(self.contacts_list.count()):
            item = self.contacts_list.item(i)
            # 比较UserRole中存储的联系人ID
            if item.data(QtCore.Qt.UserRole) == contact_id:
                # 创建新的联系人项（包含更新后的预览信息）
                _, new_widget = self.create_contact_item(contact_id)
                # 替换现有的widget，更新预览
                self.contacts_list.setItemWidget(item, new_widget)
                break

    def load_current_contact_messages(self):
        """加载当前选中联系人的消息"""
        # 清空现有消息列表
        self.msg_list.clear()
        # 遍历消息列表并创建消息气泡
        for m in self.messages[self.current_contact_id]:
            item = QtWidgets.QListWidgetItem()
            # 确保消息项不可选中（冗余保障）
            item.setFlags(item.flags() & ~QtCore.Qt.ItemIsSelectable)
            widget = self.create_message_bubble(
                f'[{m["time"]}]\n{m["content"]}', is_me=m['is_me'])
            item.setSizeHint(widget.sizeHint())
            self.msg_list.addItem(item)
            self.msg_list.setItemWidget(item, widget)
        self.msg_list.scrollToBottom()

    # ----------------------------------------- 绑定事件

    def copy_my_id(self):
        """将用户ID复制到剪贴板"""
        QtWidgets.QApplication.clipboard().setText(self.user_id)
        self.statusBar().showMessage("我的 UUID 已复制到剪贴板", 1500)

    async def delete_friend_confirm(self, contact_id: str):
        """显示删除好友确认对话框并执行删除操作"""
        # 获取好友昵称用于确认信息
        friend_name = self.contact_id_to_nickname[contact_id]

        # 显示确认对话框
        reply = QtWidgets.QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除好友 {friend_name} 吗？",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )

        if reply == QtWidgets.QMessageBox.Yes:
            result = await delete_friend(contact_id)
            if result['code'] != 20000:
                QtWidgets.QMessageBox.critical(
                    None, "错误", result['message'])
                return
            # 判断是否是当前选中联系人
            if contact_id == self.current_contact_id:
                self.current_contact_id = None
                self.chat_header.setText("")
                self.msg_list.clear()
            await self.on_friend_list_updated()
            QtWidgets.QMessageBox.information(
                None, "成功", f"已删除好友 {friend_name}")

    def copy_contact_id(self, contact_id):
        """将联系人ID复制到剪贴板"""
        QtWidgets.QApplication.clipboard().setText(contact_id)
        nickname = self.contact_id_to_nickname.get(contact_id, "未知联系人")
        self.statusBar().showMessage(f"{nickname} 的 UUID 已复制到剪贴板", 1500)

    def on_contact_selected(self, current, previous):
        """联系人选择变化事件处理"""
        if current:
            # 保存当前联系人信息
            self.current_contact_id = current.data(QtCore.Qt.UserRole)
            self.chat_header.setText(
                f"{self.contact_id_to_nickname[self.current_contact_id]}")
            self.load_current_contact_messages()

    def show_contacts_context_menu(self, position):
        """显示联系人列表右键菜单"""
        # 获取右键点击的项
        item = self.contacts_list.itemAt(position)
        if item:
            contact_id = item.data(QtCore.Qt.UserRole)
            if contact_id:
                # 创建右键菜单
                menu = QtWidgets.QMenu()
                copy_uuid_action = menu.addAction("复制 UUID")

                # 连接菜单项的触发信号
                copy_uuid_action.triggered.connect(
                    lambda: self.copy_contact_id(contact_id))

                # 在点击位置显示菜单
                menu.exec_(self.contacts_list.mapToGlobal(position))

    async def send_message(self):
        """发送消息功能"""
        # 获取并验证输入文本
        text = self.input_edit.toPlainText().strip()
        if not text:
            self.statusBar().showMessage("消息为空", 1200)
            return

        # 保存消息到数据结构
        if self.current_contact_id:
            await self.ws_client.private_chat(self.current_contact_id, text)
            # self.messages[self.current_contact_id].append({
            #     'is_me': True,
            #     'content': text,
            #     'time': QtCore.QDateTime.currentDateTime().toString("MM-dd HH:mm")
            # })
            self.statusBar().showMessage(
                f"{QtCore.QDateTime.currentDateTime().toString("yyyy-MM-dd HH:mm:ss")} 发送成功", 1200)
            self.input_edit.clear()  # 清空输入框
            # self.load_current_contact_messages()
            # self.update_single_contact_preview(
            #     self.current_contact_id)  # 更新当前联系人的预览
        else:
            QtWidgets.QMessageBox.warning(
                self, "警告", "请先选择联系人")

    # ----------------------------------------- 其它

    def resizeEvent(self, event):
        """窗口大小变化事件处理"""
        super().resizeEvent(event)
        # 窗口尺寸变化时更新气泡宽度
        self._update_bubble_max_widths()

    def moveEvent(self, event):
        """窗口移动事件处理，在多屏环境下拖动窗口时，需要更新气泡宽度以适应不同DPI或分辨率的屏幕"""
        super().moveEvent(event)
        # 在多屏拖动时也尝试更新（某些平台需监听 moveEvent）
        self._update_bubble_max_widths()

    def _update_bubble_max_widths(self):
        """更新所有消息气泡的最大宽度

        功能:
            - 在窗口大小变化或屏幕切换时调整气泡宽度
            - 确保气泡宽度符合预设比例和最小宽度要求
            - 刷新所有消息项的大小
        """
        try:
            vw = max(200, self.msg_list.viewport().width())
            max_w = int(vw * BUBBLE_RATIO)
            if max_w < MIN_BUBBLE_WIDTH:
                max_w = MIN_BUBBLE_WIDTH
            for i in range(self.msg_list.count()):
                item = self.msg_list.item(i)
                widget = self.msg_list.itemWidget(item)
                if not widget:
                    continue
                bubble = widget.findChild(QtWidgets.QLabel, "bubble")
                if bubble:
                    bubble.setMaximumWidth(max_w)
                    item.setSizeHint(widget.sizeHint())
        except Exception:
            pass

    # ----------------------------------------- 信号处理

    def on_nickname_updated(self, new_nickname: str):
        """处理昵称更新信号"""
        if self.nickname != new_nickname:
            self.nickname = new_nickname
            self.nickname_label.setText(new_nickname)
            self.me_avatar.setText(new_nickname[:2])
            self.me_avatar.setStyleSheet(
                f"border-radius:20px;background:{color_for_name(new_nickname)};color:white;font-weight:700;"
            )

    async def on_friend_list_updated(self):
        """处理好友列表更新信号"""
        result = await me()
        if result['code'] != 20000:
            QtWidgets.QMessageBox.critical(
                self, "错误", result['message'])
            return
        self.contact_id_to_nickname = result['data']['friends_info']
        self.ui_reset_contacts()

    def on_chat_message_updated(self, contact_id: str, message: dict):
        """处理聊天消息更新信号"""
        self.messages[contact_id].append(message)
        self.update_single_contact_preview(contact_id)
        if contact_id == self.current_contact_id:
            self.load_current_contact_messages()
