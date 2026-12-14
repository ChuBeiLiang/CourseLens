"""STEP 2：ASGI请求体字节上限，早于JSON/Pydantic解析。

不能只信Content-Length；无该请求头或流式分块也按实际收到的字节累计。
只缓存最多250000字节，超限立即413，不将大包继续交给业务层。
"""
from starlette.responses import JSONResponse

MAX_BODY_BYTES = 250000


class BodyLimitMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] not in ('POST', 'PUT', 'PATCH'):
            return await self.app(scope, receive, send)
        chunks, size = [], 0
        for key, value in scope['headers']:
            if key.lower() == b'content-length':
                try:
                    declared = int(value)
                except ValueError:
                    return await JSONResponse({'detail': '请求长度不合法。'}, status_code=400)(scope, receive, send)
                if declared < 0:
                    return await JSONResponse({'detail': '请求长度不合法。'}, status_code=400)(scope, receive, send)
                if declared > MAX_BODY_BYTES:
                    return await JSONResponse({'detail': '材料过大'}, status_code=413)(scope, receive, send)
        while True:
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
            chunk = message.get('body', b'')
            size += len(chunk)
            if size > MAX_BODY_BYTES:
                return await JSONResponse({'detail': '材料过大'}, status_code=413)(scope, receive, send)
            chunks.append(chunk)
            if not message.get('more_body', False):
                break
        delivered = False

        async def replay():
            # 下游FastAPI仍按正常ASGI协议读取，只是读取的是已经限量的字节。
            nonlocal delivered
            if not delivered:
                delivered = True
                return {'type': 'http.request', 'body': b''.join(chunks), 'more_body': False}
            return await receive()

        await self.app(scope, replay, send)
