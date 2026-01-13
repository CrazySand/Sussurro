from PyQt5 import QtCore


class AppSignals(QtCore.QObject):
    """应用程序全局信号管理类"""
    # 登录成功信号
    login_success = QtCore.pyqtSignal(str, str, str, dict)
    # 昵称更新信号
    nickname_updated = QtCore.pyqtSignal(str)
    # 好友列表更新信号
    friend_list_updated = QtCore.pyqtSignal()
    # 聊天消息更新信号
    chat_message_updated = QtCore.pyqtSignal(str, dict)


# 创建全局信号实例
app_signals = AppSignals()


def color_for_name(name: str):
    """
    根据用户名生成一个稳定的颜色值

    参数:
        name (str): 用户名

    返回:
        str: HSL格式的颜色字符串，用于头像背景色
    """
    h = sum(ord(c) for c in name) % 360
    return f"hsl({h}, 60%, 60%)"
