import uuid
from utils import UTC_PLUS_8
from tortoise.models import Model
from tortoise.fields import *
from tortoise.expressions import Q

__all__ = [
    "PrivateMessage",
    "create_private_message",
]


class PrivateMessage(Model):
    """私聊消息表"""

    id = IntField(pk=True)
    message_id = UUIDField(default=uuid.uuid4, unique=True)  # 消息唯一标识符，自动生成

    # 待做外键关联
    sender_id = UUIDField()  # 发送者 UUID
    receiver_id = UUIDField()  # 接收者 UUID
    content = TextField()  # 消息内容，文本类型

    is_delivered = BooleanField(default=False)  # 消息是否已投递
    is_read = BooleanField(default=False)  # 消息是否已读

    created_at = DatetimeField(auto_now_add=True)
    updated_at = DatetimeField(auto_now=True)

    class Meta:
        table = "message"
        indexes = (("sender_id", "receiver_id"),)


async def create_private_message(
    sender_id: str,
    receiver_id: str,
    content: str,
):
    """创建私聊消息"""
    await PrivateMessage.create(
        sender_id=sender_id, receiver_id=receiver_id, content=content
    )


async def get_friends_messages(
    user_id: str,
    friend_id: str,
) -> list[dict]:
    """获取与好友的双向消息记录，按时间升序，并格式化输出"""
    # 查询双方互发的消息，并按创建时间排序
    msgs = await PrivateMessage.filter(
        (Q(sender_id=user_id) & Q(receiver_id=friend_id)) |
        (Q(sender_id=friend_id) & Q(receiver_id=user_id))
    ).order_by("created_at").all()

    # 组装期望的输出结构
    result = []
    for m in msgs:
        # 格式：MM-DD HH:MM
        t = m.created_at.astimezone(UTC_PLUS_8).strftime("%m-%d %H:%M")
        result.append({
            "is_me": str(m.sender_id) == str(user_id),
            "content": m.content,
            "time": t,
        })
    return result
