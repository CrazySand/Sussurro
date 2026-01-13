from fastapi.responses import JSONResponse


class CrazyResponse(JSONResponse, Exception):
    """响应类, 可以在路由函数中被 return 或 raise, 会被全局异常处理器捕获并处理"""

    def __init__(
        self,
        code: str | int,  # 该次请求在业务逻辑上返回的业务码
        message: str,  # 该次请求在前端展示的结果消息
        data: dict | list | None = None,  # 该次请求返回的数据
        _http_status_code: int = 200,
    ):
        super().__init__(
            status_code=_http_status_code,
            content={
                "code": code,
                "message": message,
                "data": data,
            },
        )


class XCrazyResponse(CrazyResponse):

    def __init__(
        self,
        status_info: tuple[str | int, str],  # 应为 StatusInfo 或其子类的属性值
        data: dict | list | None = None
    ):
        super().__init__(
            code=status_info[0],
            message=status_info[1],
            data=data,
        )


class StatusInfo:

    # ------------------- common ------------------------
    SUCCESS = (20000, "成功")
    FAIL = (40000, "失败")
    VALIDATION_ERROR = (42200, "请求参数错误")
    AUTHENTICATION_ERROR = (40100, "认证失败")
    PERMISSION_DENIED = (40300, "权限不足")
    # ------------------- common ------------------------
    USERNAME_EXISTS = (40001, "用户名已存在")
    USER_NOT_FOUND_OR_WRONG_PASSWORD = (40002, "用户名或密码错误")
    USER_NOT_FOUND = (40003, "用户不存在")
    FRIEND_CANNOT_ADD_SELF = (40004, "不能添加自己为好友")
    RELATIONSHIP_NOT_FOUND = (40005, "好友关系不存在")
    FRIEND_RELATIONSHIP_EXISTS = (40006, "好友关系已存在")
