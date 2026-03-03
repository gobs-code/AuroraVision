import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.types import ASGIApp, Receive, Scope, Send
from app.config import get_settings
from app.database import init_db
from app.api import auth, upload, generate, tasks, history, editor

settings = get_settings()

# Ensure directories exist before mounting
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs("./generated", exist_ok=True)


# ---------------------------------------------------------------------------
# Middleware: 修复 axios 手动设置 Content-Type: multipart/form-data 时
# 缺少 boundary 导致 FastAPI 返回 400 的问题。
# 从请求体第一行提取实际 boundary，补全到 Content-Type header 中。
# ---------------------------------------------------------------------------
class FixMultipartBoundaryMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        raw_ct = headers.get(b"content-type", b"").decode()

        # 只处理 multipart/form-data 且没有 boundary 的情况
        if not (raw_ct.startswith("multipart/form-data") and "boundary" not in raw_ct):
            await self.app(scope, receive, send)
            return

        # 读取第一块 body 来提取 boundary
        first_body = b""
        first_msg = None

        async def patched_receive():
            nonlocal first_body, first_msg
            if first_msg is not None:
                msg = first_msg
                first_msg = None  # 只回放一次
                return msg
            return await receive()

        msg = await receive()
        first_msg = msg
        first_body = msg.get("body", b"")

        # multipart body 以 --<boundary>\r\n 开头
        if first_body.startswith(b"--"):
            end = first_body.find(b"\r\n")
            if end > 2:
                boundary = first_body[2:end].decode()
                fixed_ct = f"multipart/form-data; boundary={boundary}".encode()
                new_headers = [
                    (k, fixed_ct) if k == b"content-type" else (k, v)
                    for k, v in scope["headers"]
                ]
                scope = dict(scope, headers=new_headers)

        await self.app(scope, patched_receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

# 修复 multipart boundary（必须在 CORS 之前添加，最外层）
app.add_middleware(FixMultipartBoundaryMiddleware)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploads and generated images
app.mount("/api/files", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/api/generated", StaticFiles(directory="./generated"), name="generated")

# Routers
app.include_router(auth.router)
app.include_router(upload.router)
app.include_router(generate.router)
app.include_router(tasks.router)
app.include_router(history.router)
app.include_router(editor.router)


# WebSocket connections manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, task_id: str, websocket: WebSocket):
        await websocket.accept()
        if task_id not in self.active_connections:
            self.active_connections[task_id] = []
        self.active_connections[task_id].append(websocket)

    def disconnect(self, task_id: str, websocket: WebSocket):
        if task_id in self.active_connections:
            self.active_connections[task_id].remove(websocket)
            if not self.active_connections[task_id]:
                del self.active_connections[task_id]

    async def send_progress(self, task_id: str, data: dict):
        if task_id in self.active_connections:
            for ws in self.active_connections[task_id]:
                try:
                    await ws.send_json(data)
                except Exception:
                    pass


manager = ConnectionManager()


@app.websocket("/ws/tasks/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await manager.connect(task_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(task_id, websocket)


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME, "v": "20260303b"}
