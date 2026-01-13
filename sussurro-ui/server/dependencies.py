
from security import TokenManager
from response import XCrazyResponse as R, StatusInfo as S
from models_crud.user import User
from fastapi import Header, Depends


async def authenticate(
    authorization: str | None = Header(default=None, alias="Authorization")
) -> dict:
    """只做身份认证, 不做权限检查"""
    if not authorization or not authorization.startswith("Bearer "):
        raise R(S.AUTHENTICATION_ERROR)
    access_token = authorization[7:]
    payload = TokenManager.decode_access_token(access_token)
    if not payload:
        raise R(S.AUTHENTICATION_ERROR)
    # 验证 token 版本号, 查数据库中的用户权限, 添加到 payload 里
    user = await User.get_or_none(user_id=payload["user_id"])
    if not user:
        raise R(S.AUTHENTICATION_ERROR)
    if user.token_version != payload["token_version"]:
        raise R(S.AUTHENTICATION_ERROR)
    # 把 token 解码的 payload 信息替换为从数据库查询到的最新信息
    payload["user_id"] = str(user.user_id)
    payload["token_version"] = user.token_version
    return payload


def get_user_id(payload: dict = Depends(authenticate)) -> str:
    return payload["user_id"]
