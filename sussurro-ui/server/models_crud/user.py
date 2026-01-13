import uuid
import asyncio
from tortoise.expressions import F, Q
from tortoise.models import Model
from tortoise.fields import *


__all__ = [
    # models
    "User",
    "Friend",
    # user ops
    "create_user",
    "get_user_password_hash",
    "get_user_info",
    "update_user_info",
    "plus_token_version",
    # friend ops
    "add_friend",
    "delete_friend",
    "set_friend_remark",
    "get_friends_info",
]


class User(Model):
    """用户表"""
    id = IntField(pk=True)
    user_id = UUIDField(default=uuid.uuid4, unique=True)  # 用户唯一标识符，自动生成

    username = CharField(max_length=255, unique=True)  # 用户名，唯一
    password_hash = CharField(max_length=255)  # 存储哈希后的密码
    nickname = CharField(max_length=255)  # 昵称
    # contact_uuids = JSONField(default=list)  # 联系人 UUID 列表，存储为 JSON 数组

    token_version = IntField(default=0)  # 令牌版本号，用于强制用户重新登录
    created_at = DatetimeField(auto_now_add=True)
    updated_at = DatetimeField(auto_now=True)

    class Meta:
        table = "user"


class Friend(Model):
    """好友表"""
    id = IntField(pk=True)

    user_id = UUIDField()
    friend_id = UUIDField()
    remark = CharField(max_length=255)  # 好友备注

    is_deleted = BooleanField(default=False)  # 是否已删除
    created_at = DatetimeField(auto_now_add=True)
    updated_at = DatetimeField(auto_now=True)

    class Meta:
        table = "friend"
        unique_together = ("user_id", "friend_id")


async def create_user(
    username: str,
    password_hash: str,
    nickname: str
) -> str | None:
    """创建用户

    Args:
        username (str): 用户名
        password_hash (str): 哈希后的密码
        nickname (str): 昵称

    Returns:
        str: 创建成功，返回用户 UUID 字符串
        None: 创建失败，用户名已存在
    """
    entry, created = await User.get_or_create(
        username=username,
        defaults={
            "password_hash": password_hash,
            "nickname": nickname
        },
    )
    if not created:
        return None
    return str(entry.user_id)


async def get_user_password_hash(
    username: str,
) -> str | None:
    """获取用户的密码哈希值

    Args:
        username (str): 用户名

    Returns:
        str: 密码哈希值
        None: 用户不存在
    """
    user = await User.get_or_none(username=username)
    if user is None:
        return None
    return user.password_hash


async def get_user_info(
    user_id: str | None = None,
    username: str | None = None,
) -> dict | None:
    """获取用户信息

    Args:
        username (str): 用户名

    Returns:
        dict: 用户信息字典
        None: 用户不存在
    """
    if user_id is not None:
        user = await User.get_or_none(user_id=user_id)
    elif username is not None:
        user = await User.get_or_none(username=username)
    else:
        user = None
    if user is None:
        return None
    return {
        "user_id": str(user.user_id),
        "nickname": user.nickname,
        "friends_info": await get_friends_info(user.user_id),
        "token_version": user.token_version,
    }


async def update_user_info(
    user_id: str,
    nickname: str | None,
    password_hash: str | None,
):
    """更新用户信息

    Args:
        user_id (str): 用户 UUID 字符串
        nickname (str | None): 昵称
        password_hash (str | None): 哈希后的密码

    Returns:
        None: 无更新内容
        True: 更新成功
        False: 用户不存在
    """
    update_data = {}
    if password_hash is not None:
        update_data["password_hash"] = password_hash
    if nickname is not None:
        update_data["nickname"] = nickname

    if not update_data:
        return None
    result = await User.filter(user_id=user_id).update(**update_data)
    if result == 0:
        return False
    return True


async def plus_token_version(
    user_id: str,
) -> int:
    """用户令牌版本号加一, 用于强制用户重新登录

    Args:
        user_id (str): 用户 UUID 字符串

    Returns:
        0: 用户不存在
        1: 更新成功
    """
    await User.filter(user_id=user_id).update(token_version=F("token_version") + 1)


async def add_friend(
    user_id: str,
    friend_id: str,
) -> bool | None:
    """添加好友

    Args:
        user_id (str): 用户 UUID 字符串
        friend_id (str): 好友用户 UUID 字符串

    Returns:
        None: 好友关系已存在
        False: 用户不存在
        True: 添加成功
    """
    user_exists, friend_exists = await asyncio.gather(
        User.get_or_none(user_id=user_id),
        User.get_or_none(user_id=friend_id)
    )
    if not user_exists or not friend_exists:
        return False

    # 排序后存储
    # uid1, uid2 = sorted([user_id, friend_id])
    entry = await Friend.get_or_none(user_id=user_id, friend_id=friend_id)
    if entry is not None:
        if entry.is_deleted:
            entry.is_deleted = False
            await entry.save()
            return True
        else:
            return None
    else:
        await Friend.create(
            user_id=user_id,
            friend_id=friend_id,
            remark="",
        )
    return True


async def delete_friend(user_id: str, friend_id: str) -> bool:
    """删除好友

    Args:
        user_id (str): 用户 UUID 字符串
        friend_id (str): 好友用户 UUID 字符串

    Returns:
        False: 好友关系不存在
        True: 删除成功
    """
    entry = await Friend.get_or_none(user_id=user_id, friend_id=friend_id, is_deleted=False)
    if entry is None:
        return False
    entry.is_deleted = True
    await entry.save()
    return True


async def set_friend_remark(
    user_id: str,
    friend_id: str,
    remark: str,
) -> bool:
    """设置好友备注

    Args:
        user_id (str): 用户 UUID 字符串
        friend_id (str): 好友用户 UUID 字符串
        remark (str): 好友备注

    Returns:
        False: 用户不存在
        True: 设置成功
        None: 好友关系不存在
    """
    user_exists, friend_exists = await asyncio.gather(
        User.get_or_none(user_id=user_id),
        User.get_or_none(user_id=friend_id)
    )
    if not user_exists or not friend_exists:
        return False

    entry = await Friend.get_or_none(user_id=user_id, friend_id=friend_id)
    if entry is None:
        return None

    entry.remark = remark
    await entry.save()
    return True


async def get_friends_info(
    user_id: str,
) -> dict:
    """获取用户的联系人 UUID 列表及昵称

    Args:
        user_id (str): 用户 UUID 字符串

    Returns:
        dict: 好友 UUID 到昵称的映射
    """
    friends = await Friend.filter(user_id=user_id, is_deleted=False).all()
    # 获取所有好友的 user_id
    friend_ids = [friend.friend_id for friend in friends]
    # 查询好友昵称
    users = await User.filter(user_id__in=friend_ids).all()
    user_map = {str(user.user_id): user.nickname for user in users}

    result = {}
    for friend in friends:
        fid = str(friend.friend_id)
        nickname = user_map.get(fid, "")
        result[fid] = friend.remark if friend.remark != "" else nickname
    return result


async def is_friend_bidirectional(
    user_id: str,
    friend_id: str,
) -> bool:
    """判断两个用户是否互为好友（A->B 与 B->A 都存在）"""
    cnt = await Friend.filter(
        is_deleted=False
    ).filter(
        (Q(user_id=user_id) & Q(friend_id=friend_id)) |
        (Q(user_id=friend_id) & Q(friend_id=user_id))
    ).count()
    return cnt == 2
