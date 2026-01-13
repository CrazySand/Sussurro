from config import BASE_API_URL, TIMEOUT
import httpx


class HTTPClient:

    def __init__(self):
        self.client = httpx.AsyncClient(base_url=BASE_API_URL, timeout=TIMEOUT)

    async def post(
        self,
        endpoint: str,
        json: dict,
    ):
        """发送 POST 请求"""
        try:
            response = await self.client.post(
                url=endpoint,
                json=json,
            )
            return response.json()
        except Exception as e:
            return {
                "code": 0,
                "message": '网络异常',
                "data": None
            }

    async def get(
        self,
        endpoint: str,
        params: dict = None,
    ):
        """发送 GET 请求"""
        try:
            response = await self.client.get(
                url=endpoint,
                params=params,
            )
            return response.json()
        except Exception as e:
            return {
                "code": 0,
                "message": '网络异常',
                "data": None
            }

    def update_auth_token(self, new_token: str):
        """更新认证令牌"""
        self.client.headers.update({
            "Authorization": f"Bearer {new_token}"
        })


client = HTTPClient()
