from config import WS_URI
from utils import app_signals
from api.base import client
from enum import Enum
import json
import websockets
from PyQt5 import QtWidgets


class CodeEnum(int, Enum):
    """消息代码枚举"""
    # -- 客户端 -> 服务器 --
    C_PRIVATE_CHAT = 10001  # 请求发送私聊消息
    C_CONNECT = 10002  # 连接请求
    # -- 服务器 -> 客户端 --
    S_PRIVATE_CHAT = 20001  # 接受私聊消息
    S_ERROR = 20002  # 错误消息
    S_CONNECT = 20003  # 连接成功


class WSClient:

    def __init__(self, token: str):
        self.token = token
        self.ws = None

    async def connect(self):
        # 实际建立WebSocket连接
        self.ws = await websockets.connect(
            WS_URI, additional_headers={
                "Authorization": f"Bearer {self.token}"
            })
        # 发送连接请求
        await self.send_message({
            "code": CodeEnum.C_CONNECT,
            "data": None,
        })

    async def send_message(self, message: dict):
        if self.ws is None:
            raise ConnectionError("WebSocket连接尚未建立")
        await self.ws.send(json.dumps(message))

    async def receive_messages_forever(self):
        if self.ws is None:
            raise ConnectionError("WebSocket连接尚未建立")
        async for message in self.ws:
            message = json.loads(message)
            match message['code']:
                case CodeEnum.S_PRIVATE_CHAT:
                    # 触发聊天消息更新信号
                    app_signals.chat_message_updated.emit(
                        message['data']['contact_id'],
                        {
                            'is_me': message['data']['is_me'],
                            'content': message['data']['content'],
                            'time': message['data']['time'],
                        }
                    )
                case CodeEnum.S_ERROR:
                    QtWidgets.QMessageBox.critical(
                        None, "错误", message['data']['content'])

    async def private_chat(self, receiver_id: str, content: str):
        await self.send_message({
            "code": CodeEnum.C_PRIVATE_CHAT,
            "data": {
                "receiver_id": receiver_id,
                "content": content,
            },
        })


async def get_history_messages():
    return await client.get("/chat/history")
