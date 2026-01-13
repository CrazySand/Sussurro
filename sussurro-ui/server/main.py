from router.user import user_router
from router.chat import chat_router
from response import CrazyResponse, XCrazyResponse as R, StatusInfo as S
from config import SERVER_PORT, WORKERS, RELOAD, DOCS_URL, REDOC_URL, DATABASE_URI
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from tortoise.contrib.fastapi import register_tortoise

# -------------------------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """异步上下文管理器, 用于在应用程序的生命周期内执行一些操作"""
    # -------------------------------------
    # app 启动时执行的代码
    # 设置数据库时间字段的时区为上海(UTC+8), 这里可以注释掉, 之后在数据模型中定义 _to_dict 方法时手动转换时区
    from tortoise import Tortoise
    Tortoise._init_timezone(use_tz=False, timezone='Asia/Shanghai')
    # -------------------------------------
    yield
    # -------------------------------------
    # app 关闭时执行的代码
    ...
    # -------------------------------------

app = FastAPI(lifespan=lifespan, docs_url=DOCS_URL, redoc_url=REDOC_URL)

# ------------------------------------------ 中间件 ------------------------------------------

# 注册 Tortoise ORM 到 FastAPI
register_tortoise(
    app,
    db_url=DATABASE_URI,
    modules={
        "models": [
            "models_crud.user",
            "models_crud.chat"
        ]
    },
    generate_schemas=True,  # 自动生成数据库表结构
    # 数据库异常处理器
    # add_exception_handlers=True
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许的来源, 可以是字符串, 字符串列表, 通配符 '*'
    allow_credentials=True,  # 是否允许携带凭证 (例如, 使用 HTTP 认证, Cookie 等)
    allow_methods=["*"],  # 允许的 HTTP 方法, 可以是字符串, 字符串列表, 通配符 '*'
    allow_headers=["*"],  # 允许的 HTTP 头信息, 可以是字符串, 字符串列表, 通配符 '*'
    expose_headers=["*"],  # 允许前端访问的额外响应头, 可以是字符串, 字符串列表
    max_age=600,  # 请求的缓存时间, 以秒为单位
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """添加路由处理时间到响应头(生产环境建议禁用)"""
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# ------------------------------------------ 全局异常处理器 ------------------------------------------


@app.exception_handler(CrazyResponse)
async def http_response_handler(request: Request, exc: CrazyResponse):
    """CrazyResponse 在任意栈中被抛出, 由 FastAPI 捕获并返回给客户端"""
    return exc


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """重构 pydantic 的请求体参数校验异常, 返回自定义的响应格式"""
    errors = []
    for error in exc.errors():
        error_dict = {
            "loc": error.get("loc", []),
            "msg": error.get("msg", ""),
            "type": error.get("type", ""),
        }
        errors.append(error_dict)
    raise R(S.VALIDATION_ERROR, errors)

# ------------------------------------------ 路由注册，启动服务 ----------------------------------------

app.include_router(user_router, prefix="/api/user")
app.include_router(chat_router, prefix="/api/chat")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=SERVER_PORT,
                workers=WORKERS, reload=RELOAD)
