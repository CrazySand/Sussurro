from models_crud.user import *
from dependencies import get_user_id
from security import PasswordManager, TokenManager
from utils import PdUUIDField
import re
from response import StatusInfo as S, XCrazyResponse as R
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator


user_router = APIRouter()


class LoginSchema(BaseModel):
    username: str = Field(min_length=5, max_length=20)
    password: str = Field(min_length=6, max_length=20)


class SignupSchema(BaseModel):
    username: str
    password: str

    @field_validator("username")
    def validate_username(cls, value: str) -> str:
        """验证用户名格式是否正确"""
        if not re.match(r"^\w{5,20}$", value):
            raise ValueError()
        return value

    @field_validator("password")
    def validate_password(cls, value: str) -> str:
        """验证密码格式是否正确"""
        if not re.match(r"^\w{6,20}$", value):
            raise ValueError()
        return value


class UpdateMyInfoSchema(BaseModel):
    nickname: str | None = None
    new_password: str | None = None

    @field_validator("nickname")
    def validate_nickname(cls, value: str) -> str:
        """验证昵称格式是否正确"""
        if not re.match(r"^[\u4e00-\u9fa5\w]{1,12}$", value):
            raise ValueError()
        return value

    @field_validator("new_password")
    def validate_password(cls, value: str) -> str:
        """验证密码格式是否正确"""
        if not re.match(r"^\w{6,20}$", value):
            raise ValueError()
        return value


class AddFriendSchema(BaseModel):
    friend_id: str = PdUUIDField()


class SetFriendRemarkSchema(BaseModel):
    friend_id: str = PdUUIDField()
    remark: str = Field(max_length=12)


@user_router.post("/login")
async def login(data: LoginSchema):
    password_hash_in_db = await get_user_password_hash(data.username)
    if password_hash_in_db is None:
        return R(S.USER_NOT_FOUND_OR_WRONG_PASSWORD)

    right = PasswordManager.verify_password(
        plain_password=data.password,
        hashed_password=password_hash_in_db
    )
    if not right:
        return R(S.USER_NOT_FOUND_OR_WRONG_PASSWORD)

    user_info = await get_user_info(username=data.username)
    access_token = TokenManager.generate_access_token(
        user_id=user_info['user_id'],
        token_version=user_info["token_version"]
    )
    return R(S.SUCCESS, data={
        "access_token": access_token,
        "user_id": user_info["user_id"],
        "nickname": user_info["nickname"],
        "friends_info": user_info["friends_info"]
    })


@user_router.post("/signup")
async def signup(data: SignupSchema):
    uuid = await create_user(
        username=data.username,
        password_hash=PasswordManager.hash_password(data.password),
        nickname='轻语用户'
    )
    if uuid is None:
        return R(S.USERNAME_EXISTS)
    return R(S.SUCCESS)


@user_router.get("/me")
async def get_my_info(
    user_id: str = Depends(get_user_id),
):
    """获取当前用户信息"""
    user_info = await get_user_info(user_id=user_id)
    return R(S.SUCCESS, data={
        "user_id": user_info["user_id"],
        "nickname": user_info["nickname"],
        "friends_info": user_info["friends_info"],
    })


@user_router.post("/update")
async def update_my_info(
    data: UpdateMyInfoSchema,
    user_id: str = Depends(get_user_id),
):
    """更新用户信息"""
    await update_user_info(
        user_id=user_id,
        nickname=data.nickname,
        password_hash=PasswordManager.hash_password(
            data.new_password) if data.new_password else None,
    )
    if data.new_password:
        await plus_token_version(user_id)
    return R(S.SUCCESS)


@user_router.post("/add-friend")
async def add_friend_(
    data: AddFriendSchema,
    user_id: str = Depends(get_user_id),
):
    """添加好友"""
    if user_id == data.friend_id:
        return R(S.FRIEND_CANNOT_ADD_SELF)

    result = await add_friend(
        user_id=user_id,
        friend_id=data.friend_id,
    )
    if result is False:
        return R(S.USER_NOT_FOUND)
    elif result is None:
        return R(S.FRIEND_RELATIONSHIP_EXISTS)
    return R(S.SUCCESS)


@user_router.post("/set-friend-remark")
async def set_friend_remark_(
    data: SetFriendRemarkSchema,
    user_id: str = Depends(get_user_id),
):
    """设置好友备注"""
    result = await set_friend_remark(
        user_id=user_id,
        friend_id=data.friend_id,
        remark=data.remark
    )
    if result is None:
        return R(S.RELATIONSHIP_NOT_FOUND)
    elif result is False:
        return R(S.USER_NOT_FOUND)
    return R(S.SUCCESS)


@user_router.post("/remove-friend")
async def remove_friend(
    data: AddFriendSchema,
    user_id: str = Depends(get_user_id),
):
    """删除好友"""
    result = await delete_friend(
        user_id=user_id,
        friend_id=data.friend_id,
    )
    if not result:
        return R(S.RELATIONSHIP_NOT_FOUND)
    return R(S.SUCCESS)
