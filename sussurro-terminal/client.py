import asyncio
import json
from enum import Enum
import uuid
import websockets
import sys
import ssl


class Colors:
    """ANSI 颜色代码"""

    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    RESET = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"

    @staticmethod
    def string(text, color_code):
        """带颜色的文字"""
        return f"{color_code}{text}{Colors.RESET}"


def move_cursor_up(lines=1):
    """将光标向上移动指定行数"""
    sys.stdout.write(f"\033[{lines}A")
    sys.stdout.flush()


def move_cursor_down(lines=1):
    """将光标向下移动指定行数"""
    sys.stdout.write(f"\033[{lines}B")
    sys.stdout.flush()


class CodeEnum(int, Enum):
    """消息代码枚举"""

    C_S_PRIVATE_MESSAGE = 10001  # client -> server 发送私聊消息
    S_C_PRIVATE_MESSAGE = 10002  # client <- server 接收私聊消息
    S_C_SELF_MESSAGE = 10003  # client <- server 接收自己的消息
    C_S_CONNECT = 20001  # client -> server 连接请求
    S_C_ERROR = 40001  # server -> client 错误消息


async def async_input(prompt: str = "") -> str:
    """支持刷新的异步输入函数"""
    loop = asyncio.get_event_loop()
    # 显示提示并获取输入
    user_input = await loop.run_in_executor(None, input, prompt)
    return user_input


async def stop():
    print(Colors.string("\n🔴 连接已关闭。", Colors.RED), end="\n", flush=True)
    await async_input(Colors.string("💡 按回车键退出...", Colors.YELLOW))
    asyncio.get_event_loop().stop()


async def send_messages(user_id: str, receiver_id: str, websocket):
    """发送消息的任务"""
    try:
        while True:
            content = await async_input("> ")

            move_cursor_up()  # 向上移动光标
            print(f'\r{"    " * len(content)}', end="\r")  # 清除输入行

            await websocket.send(
                json.dumps(
                    {
                        "user_id": user_id,
                        "code": CodeEnum.C_S_PRIVATE_MESSAGE,
                        "data": {
                            "receiver_id": receiver_id,
                            "content": content,
                        },
                    }
                )
            )
    except websockets.exceptions.ConnectionClosedOK:
        await stop()


async def receive_messages(websocket):
    """接收消息的任务 - 使用 while True 循环"""
    try:
        async for message in websocket:
            message = json.loads(message)

            code = message["code"]
            data = message["data"]
            match code:
                case CodeEnum.S_C_PRIVATE_MESSAGE:
                    print(
                        Colors.string(
                            f"\n[{data['sender_name']}]: {data['content']}",
                            Colors.CYAN,
                        ),
                        end="\n> ",
                        flush=True,
                    )
                    await asyncio.sleep(0.1)
                case CodeEnum.S_C_SELF_MESSAGE:
                    print(
                        Colors.string(
                            f"\n[我]: {data['content']}",
                            Colors.GREEN,
                        ),
                        end="\n> ",
                        flush=True,
                    )
                    await asyncio.sleep(0.1)
                case CodeEnum.S_C_ERROR:
                    print(
                        Colors.string(
                            f"\r[系统消息]: {data['content']}",
                            Colors.RED,
                        ),
                        end="\n> ",
                        flush=True,
                    )
                    await asyncio.sleep(0.1)

    except websockets.exceptions.ConnectionClosedOK:
        await stop()


async def main():

    server_address = "ws://106.53.213.65:8765"
    # server_address = "ws://127.0.0.1:8765"

    # 美化连接初始化界面
    print(Colors.string("=" * 50, Colors.BLUE))
    print(Colors.string("🚀 聊天客户端启动", Colors.BOLD + Colors.CYAN))
    print(Colors.string("-" * 50, Colors.BLUE))

    # 用户名输入
    username = input(Colors.string("👤 请输入您的用户名: ", Colors.YELLOW))
    print(
        Colors.string(
            f"✅ 用户名设置成功: {Colors.BOLD}{username}{Colors.RESET}",
            Colors.GREEN,
        )
    )

    print(Colors.string("-" * 50, Colors.BLUE))

    # 用户ID输入（可选）
    user_id = input(
        Colors.string("🆔 请输入您的用户ID（留空则随机生成）: ", Colors.YELLOW)
    )
    if not user_id:
        user_id = str(uuid.uuid4())
        print(
            Colors.string(
                f"🎲 已为您生成临时用户ID: {Colors.BOLD}{user_id}{Colors.RESET}",
                Colors.GREEN,
            )
        )
    else:
        print(Colors.string("✅ 使用自定义用户ID", Colors.GREEN))

    print(Colors.string("-" * 50, Colors.BLUE))

    # 对方用户ID输入
    receiver_id = input(Colors.string("📨 请输入对方的用户ID: ", Colors.YELLOW))
    print(Colors.string("-" * 50, Colors.BLUE))

    # 连接服务器
    print(
        Colors.string(f"🔗 正在连接服务器 {server_address}...", Colors.MAGENTA),
        end="\n",
        flush=True,
    )

    try:
        ws = await websockets.connect(server_address)
        print(Colors.string("✅ 连接成功!", Colors.GREEN + Colors.BOLD))

        # 发送连接请求（包含用户名）
        await ws.send(
            json.dumps(
                {
                    "user_id": user_id,
                    "code": CodeEnum.C_S_CONNECT,
                    "data": {"username": username},  # 添加用户名到连接请求
                }
            )
        )

        print(
            Colors.string(
                f"🎉 聊天会话已建立，欢迎 {Colors.BOLD}{username}{Colors.RESET}!",
                Colors.GREEN + Colors.BOLD,
            )
        )
        print(Colors.string("💡 Ctrl + C 退出聊天", Colors.CYAN))
        print(Colors.string("=" * 50, Colors.BLUE))

    except Exception as e:
        print(Colors.string(f"❌ 连接失败！错误信息: {e}", Colors.RED))
        input(Colors.string("💡 按回车键退出...", Colors.YELLOW))
        return

    # 同时运行发送和接收任务
    await asyncio.gather(
        send_messages(user_id, receiver_id, websocket=ws),
        receive_messages(ws),
        return_exceptions=False,
    )


if __name__ == "__main__":
    asyncio.run(main())
