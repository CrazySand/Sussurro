from config import ACCESS_TOKEN_SECRET_KEY, ACCESS_TOKEN_EXPIRE_SECONDS
from datetime import datetime, timezone, timedelta
import jwt
import argon2
from argon2.exceptions import VerifyMismatchError


password_hasher = argon2.PasswordHasher(
    time_cost=3,  # 迭代次数（计算成本）
    memory_cost=65536,  # 内存使用量（64MB）
    parallelism=4,  # 并行线程数
    hash_len=32,  # 哈希长度
    salt_len=16,  # 盐值长度
)


class PasswordManager:
    """高性能密码管理工具类"""
    @staticmethod
    def hash_password(password: str) -> str:
        """哈希密码"""
        return password_hasher.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        try:
            return password_hasher.verify(hashed_password, plain_password)
        except VerifyMismatchError:
            return False


class TokenManager:
    """用户令牌管理工具类"""
    @staticmethod
    def decode_access_token(token: str) -> dict | None:
        """解码用户的访问令牌, 返回用户信息"""
        try:
            decoded = jwt.decode(
                token, ACCESS_TOKEN_SECRET_KEY, algorithms=["HS256"])
            return {
                "user_id": decoded.get("sub"),
                "token_version": decoded.get("token_version"),
            }
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            return None  # 无效的令牌或已过期

    @staticmethod
    def generate_access_token(user_id: str, token_version: int) -> str:
        """生成 access_token"""
        now = datetime.now(timezone.utc)
        expire = now + timedelta(seconds=ACCESS_TOKEN_EXPIRE_SECONDS)

        to_encode = {
            "sub": user_id,
            "iat": int(now.timestamp()),
            # expire 是过期时间戳, 在后续的 jwt 解码中会被检查, 如果当前时间大于过期时间, 则 token 无效, 抛出 jwt.ExpiredSignatureError
            "exp": int(expire.timestamp()),
            "token_version": token_version,  # 用于实现 token 作废功能
        }

        access_token = jwt.encode(
            to_encode, ACCESS_TOKEN_SECRET_KEY, algorithm="HS256")
        return access_token
