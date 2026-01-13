from enum import Enum
import asyncio
import json
import websockets

ws_client_addr = lambda ws: f"{ws.remote_address[0]}:{ws.remote_address[1]}"


class CodeEnum(int, Enum):
    """消息代码枚举"""

    C_S_PRIVATE_MESSAGE = 10001  # client -> server 发送私聊消息
    S_C_PRIVATE_MESSAGE = 10002  # client <- server 接收私聊消息
    S_C_SELF_MESSAGE = 10003  # client <- server 接收自己的消息
    C_S_CONNECT = 20001  # client -> server 连接请求
    S_C_ERROR = 40001  # server -> client 错误消息


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        self.active_connections: dict[
            str, websockets.asyncio.server.ServerConnection
        ] = {}
        # user_id -> 用户名
        self.user_names: dict[str, str] = {}

    def connect(self, websocket, user_id: str, username: str) -> None:
        """添加新的 WebSocket 连接"""
        self.active_connections[user_id] = websocket
        self.user_names[user_id] = username

    def disconnect(self, user_id: str) -> None:
        """移除 WebSocket 连接"""
        if user_id in self.active_connections:
            del self.active_connections[user_id]
        if user_id in self.user_names:
            del self.user_names[user_id]

    async def _send(self, receiver_id: str, code: str, data: dict) -> bool:
        """向特定用户发送消息"""
        if receiver_id not in self.active_connections:
            return False
        await self.active_connections[receiver_id].send(
            json.dumps(
                {
                    "code": code,
                    "data": data,
                }
            )
        )
        return True

    async def send_private_message(
        self, content: str, sender_id: str, receiver_id: str
    ) -> None:
        """向特定用户发送消息

        Args:
            content (str): 消息内容
            sender_id (str): 发送者 ID
            receiver_id (str): 接收者 ID
        """
        await self._send(
            receiver_id=sender_id,
            code=CodeEnum.S_C_SELF_MESSAGE,
            data={
                "content": content,
            },
        )
        await self._send(
            receiver_id,
            code=CodeEnum.S_C_PRIVATE_MESSAGE,
            data={
                "sender_id": sender_id,
                "sender_name": self.user_names[sender_id],
                "content": content,
            },
        )

    async def error(self, receiver_id: str, content: str) -> bool:
        return await self._send(
            receiver_id,
            code=CodeEnum.S_C_ERROR,
            data={
                "content": content,
            },
        )


connect_manager = ConnectionManager()


async def handle_connection(websocket):
    """处理客户端连接"""
    print(f"🟢 客户端连接: {ws_client_addr(websocket)}")

    try:
        async for message in websocket:
            message = json.loads(message)

            user_id = message["user_id"]  # 后续 fastapi 的 token 解析后会有 user_id
            code = message["code"]
            data = message["data"]

            match code:
                case CodeEnum.C_S_PRIVATE_MESSAGE:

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
                    if data["receiver_id"] not in connect_manager.active_connections:
                        await connect_manager.error(
                            receiver_id=user_id,
                            content="用户不存在或不在线，无法发送私聊消息",
                        )
                        continue
                    await connect_manager.send_private_message(
                        content=data["content"],
                        sender_id=user_id,
                        receiver_id=data["receiver_id"],
                    )

                case CodeEnum.C_S_CONNECT:
                    if user_id.strip() == "" or data["username"].strip() == "":
                        await websocket.send(
                            json.dumps(
                                {
                                    "code": CodeEnum.S_C_ERROR,
                                    "data": {
                                        "content": "用户ID和用户名不能为空",
                                    },
                                }
                            )
                        )
                    else:
                        connect_manager.connect(
                            websocket, user_id, username=data["username"]
                        )
                case _:
                    await websocket.send(
                        json.dumps(
                            {
                                "code": CodeEnum.S_C_ERROR,
                                "data": {
                                    "content": "无效的消息代码",
                                },
                            }
                        )
                    )
    except websockets.exceptions.ConnectionClosed:
        connect_manager.disconnect(user_id)
        print(f"🔴 客户端断开: {ws_client_addr(websocket)}")
    except (json.JSONDecodeError, KeyError) as e:
        connect_manager.disconnect(user_id)
        print(f"❌ 无效消息格式: {ws_client_addr(websocket)}")
        print(f"🔴 客户端断开: {ws_client_addr(websocket)}")


async def main():
    server = await websockets.serve(handle_connection, "0.0.0.0", 8765)
    print(f"🚀 WebSocket 服务器已启动")
    print(f"📍 监听地址: 0.0.0.0:8765")
    await server.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
