from datetime import timezone, timedelta
from pydantic import Field

UTC_PLUS_8 = timezone(timedelta(hours=8))


def format_date_utc8(dt): return dt.astimezone(
    UTC_PLUS_8).strftime("%Y-%m-%d %H:%M:%S")


def PdUUIDField():
    """定义 UUID 字段的 Pydantic Field"""
    return Field(..., min_length=36, max_length=36)


"""
常用正则表达式：

邮箱：r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+.[a-zA-Z0-9-.]+$"
用户名：r"^\w{1,20}$"
密码：r"^\w{6,20}$"
昵称：r"^[\u4e00-\u9fa5\w]{1,12}$"
"""
