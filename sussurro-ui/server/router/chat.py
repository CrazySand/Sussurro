from dependencies import get_user_id
from models_crud.user import is_friend_bidirectional, get_friends_info
from models_crud.chat import create_private_message, get_friends_messages
from response import StatusInfo as S, XCrazyResponse as R
from enum import Enum
import json
from datetime import datetime
import asyncio
from fastapi import APIRouter, Depends, WebSocket
import starlette

chat_router = APIRouter()


class CodeEnum(int, Enum):
    """消息代码枚举"""

    # -- 客户端 -> 服务器 --
    C_PRIVATE_CHAT = 10001  # 请求发送私聊消息
    C_CONNECT = 10002  # 连接请求
    # -- 服务器 -> 客户端 --
    S_PRIVATE_CHAT = 20001  # 接受私聊消息
    S_ERROR = 20002  # 错误消息
    S_CONNECT = 20003  # 连接成功


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        # user_id -> socket 连接
        self.active_connections: dict[
            str, WebSocket
        ] = {}

    def connect(self, websocket, user_id: str):
        """添加新的 WebSocket 连接"""
        self.active_connections[user_id] = websocket

    def disconnect(self, user_id: str):
        """移除 WebSocket 连接"""
        if user_id in self.active_connections:
            del self.active_connections[user_id]

    async def _send(self, receiver_id: str, code: str, data: dict = {}) -> bool:
        """向特定用户发送消息

        Args:
            receiver_id (str): 接收者 ID
            code (str): 消息代码
            data (dict): 消息数据

        Returns:
            True: 发送成功
            False: 用户不在线
        """
        if receiver_id not in self.active_connections:
            return False
        await self.active_connections[receiver_id].send_text(
            json.dumps(
                {
                    "code": code,
                    "data": data,
                }
            )
        )
        return True

    async def send_private_chat(
        self, content: str, sender_id: str, receiver_id: str
    ):
        """私聊

        Args:
            content (str): 消息内容
            sender_id (str): 发送者 ID
            receiver_id (str): 接收者 ID
        """
        await self._send(
            receiver_id=sender_id,
            code=CodeEnum.S_PRIVATE_CHAT,
            data={
                "contact_id": receiver_id,
                "is_me": True,
                "content": content,
                "time": datetime.now().strftime("%m-%d %H:%M"),
            },
        )
        await self._send(
            receiver_id,
            code=CodeEnum.S_PRIVATE_CHAT,
            data={
                "contact_id": sender_id,
                "is_me": False,
                "content": content,
                "time": datetime.now().strftime("%m-%d %H:%M")
            }
        )

    async def error(self, receiver_id: str, content: str) -> bool:
        return await self._send(
            receiver_id,
            code=CodeEnum.S_ERROR,
            data={
                "content": content,
            },
        )


connect_manager = ConnectionManager()


@chat_router.websocket("/")
async def handle_connection(websocket: WebSocket, user_id: str = Depends(get_user_id)):
    """处理客户端连接"""
    await websocket.accept()
    while True:
        try:
            message = await websocket.receive_text()
            message = json.loads(message)
            code = message["code"]
            data = message["data"]

            match code:
                case CodeEnum.C_PRIVATE_CHAT:
                    # 校验好友关系
                    if not await is_friend_bidirectional(user_id, data["receiver_id"]):
                        await connect_manager.error(
                            receiver_id=user_id, content="对方暂未添加您为好友，无法发送私聊消息"
                        )
                        continue

                    if user_id == data["receiver_id"]:
                        await connect_manager.error(
                            receiver_id=user_id, content="不能给自己发送私聊消息"
                        )
                        continue
                    if data["receiver_id"].strip() == "":
                        await connect_manager.error(
                            receiver_id=user_id, content="接收者ID不能为空"
                        )
                        continue
                    if data["content"].strip() == "":
                        await connect_manager.error(
                            receiver_id=user_id, content="消息内容不能为空"
                        )
                        continue
                    # if data["receiver_id"] not in connect_manager.active_connections:
                    #     await connect_manager.error(
                    #         receiver_id=user_id,
                    #         content="用户不存在或不在线，无法发送私聊消息",
                    #     )
                    #     continue
                    await connect_manager.send_private_chat(
                        content=data["content"],
                        sender_id=user_id,
                        receiver_id=data["receiver_id"],
                    )
                    await create_private_message(
                        sender_id=user_id,
                        receiver_id=data["receiver_id"],
                        content=data["content"],
                    )

                case CodeEnum.C_CONNECT:
                    connect_manager.connect(
                        websocket, user_id
                    )
                    await connect_manager._send(
                        receiver_id=user_id,
                        code=CodeEnum.S_CONNECT
                    )

                case _:
                    await websocket.send(
                        json.dumps(
                            {
                                "code": CodeEnum.S_ERROR,
                                "data": {
                                    "content": "无效的消息代码",
                                },
                            }
                        )
                    )
        except (json.JSONDecodeError, KeyError, starlette.websockets.WebSocketDisconnect) as e:
            connect_manager.disconnect(user_id)
            return


@chat_router.get("/history")
async def get_history(user_id: str = Depends(get_user_id)):
    """获取聊天历史记录"""
    all_friends_id = (await get_friends_info(user_id)).keys()
    history_messages = {}

    async def _(friend_id: str):
        history_messages[friend_id] = await get_friends_messages(user_id, friend_id)
    await asyncio.gather(*[_(friend_id) for friend_id in all_friends_id])
    return R(S.SUCCESS, data=history_messages)
