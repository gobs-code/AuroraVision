import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import get_settings
from app.database import init_db
from app.api import auth, upload, generate, tasks, history, editor, analyze, clone_video, script

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger("main")

settings = get_settings()

# Ensure directories exist before mounting
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs("./generated", exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"=== AuroraVision Backend Starting ===")
    logger.info(f"SITE_URL={settings.SITE_URL}")
    logger.info(f"DATABASE_URL={settings.DATABASE_URL}")
    logger.info(f"QWEN_API_KEY={'set' if settings.QWEN_API_KEY else 'NOT SET'}")
    await init_db()
    logger.info(f"Database initialized successfully")

    # 测试阶段：所有用户积分设为50000
    from app.database import async_session
    from sqlalchemy import text
    async with async_session() as db:
        result = await db.execute(text("UPDATE users SET credits = 50000 WHERE credits < 50000"))
        await db.commit()
        logger.info(f"[STARTUP] Reset credits to 50000 for {result.rowcount} users")

    # 恢复孤儿任务：重启后仍处于 processing/analyzing 的任务标记为 failed
    async with async_session() as db:
        orphan_result = await db.execute(text(
            "UPDATE tasks SET status = 'failed', "
            "results = json_set(COALESCE(results, '{}'), '$.error', '服务重启，任务中断，请重新提交') "
            "WHERE status IN ('processing', 'analyzing')"
        ))
        await db.commit()
        if orphan_result.rowcount > 0:
            logger.warning(f"[STARTUP] Reset {orphan_result.rowcount} orphaned tasks to failed")

    yield
    # Shutdown


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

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
app.include_router(analyze.router)
app.include_router(clone_video.router)
app.include_router(script.router)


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
    return {"status": "ok", "app": settings.APP_NAME, "v": "20260303d"}
