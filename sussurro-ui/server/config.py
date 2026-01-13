SERVER_PORT = 6789
WORKERS = 1  # 工作进程数，根据 CPU 核心数调整
RELOAD = True  # 是否自动重载，生产环境关闭
DOCS_URL = "/docs"  # 接口文档，生产环境设为 None
REDOC_URL = "/redoc"  # 接口文档，生产环境设为 None

DATABASE_URI = "sqlite://db.sqlite3"

ACCESS_TOKEN_SECRET_KEY = "3270ceae93894f7091s9e423633b8fc3"
ACCESS_TOKEN_EXPIRE_SECONDS = 3600 * 24 * 7  # 7 days