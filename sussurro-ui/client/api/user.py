from api.base import client


async def login(
    username: str,
    password: str,
) -> dict:
    """登录"""
    return await client.post(
        endpoint="/user/login",
        json={
            "username": username,
            "password": password,
        },
    )


async def signup(
    username: str,
    password: str,
) -> dict:
    """注册"""
    return await client.post(
        endpoint="/user/signup",
        json={
            "username": username,
            "password": password,
        },
    )


async def update_name(
    new_name: str
):
    """更新昵称"""
    return await client.post(
        endpoint="/user/update",
        json={
            "nickname": new_name,
        },
    )


async def add_friend(
    friend_id: str,
):
    """添加好友"""
    return await client.post(
        endpoint="/user/add-friend",
        json={
            "friend_id": friend_id,
        },
    )


async def delete_friend(
    friend_id: str,
):
    """删除好友"""
    return await client.post(
        endpoint="/user/remove-friend",
        json={
            "friend_id": friend_id,
        },
    )


async def me():
    """获取好友列表"""
    return await client.get(
        endpoint="/user/me",
    )
