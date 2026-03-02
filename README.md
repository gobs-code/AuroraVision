<p align="center">
  <img src="https://img.shields.io/badge/AuroraVision-v0.1-blueviolet?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiPjxwYXRoIGQ9Im0xMiAzLTEuOTEyIDUuODEzYTIgMiAwIDAgMS0xLjI3NSAxLjI3NUwzIDEybDUuODEzIDEuOTEyYTIgMiAwIDAgMSAxLjI3NSAxLjI3NUwxMiAyMWwxLjkxMi01LjgxM2EyIDIgMCAwIDEgMS4yNzUtMS4yNzVMMjEgMTJsLTUuODEzLTEuOTEyYTIgMiAwIDAgMS0xLjI3NS0xLjI3NUwxMiAzWiIvPjwvc3ZnPg==" alt="AuroraVision" />
</p>

<h1 align="center">AuroraVision</h1>
<h3 align="center">🌈 电商视觉内容 AI 生成平台</h3>

<p align="center">
  上传商品图片 + 输入卖点描述 → AI 一键生成电商主图、详情页、短视频
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-14-black?logo=next.js" alt="Next.js" />
  <img src="https://img.shields.io/badge/FastAPI-0.109-009688?logo=fastapi" alt="FastAPI" />
  <img src="https://img.shields.io/badge/TypeScript-5.3-3178c6?logo=typescript" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-3.4-38bdf8?logo=tailwindcss" alt="Tailwind" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ed?logo=docker" alt="Docker" />
  <img src="https://img.shields.io/badge/通义千问-VL_&_Max-ff6a00" alt="Qwen" />
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT" />
</p>

---

## 目录

- [产品概述](#产品概述)
- [核心功能](#核心功能)
- [系统架构](#系统架构)
- [技术栈详解](#技术栈详解)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [一键部署](#一键部署)
- [本地开发](#本地开发)
- [API 文档](#api-文档)
- [核心流程](#核心流程)
- [AI 模型调用](#ai-模型调用)
- [页面路由](#页面路由)
- [数据模型](#数据模型)
- [配置说明](#配置说明)
- [常见问题](#常见问题)
- [迭代路线](#迭代路线)
- [贡献指南](#贡献指南)
- [License](#license)

---

## 产品概述

AuroraVision 是一个面向电商卖家的 AI 视觉内容生成平台。传统电商素材制作需要设计师花费数小时完成主图、详情页和视频的设计制作，而 AuroraVision 将这个过程缩短到 **几分钟**。

```
┌─────────────────────────────────────────────────────────┐
│                     用户输入                              │
│  · 1-5 张商品图片（实拍、白底图、竞品参考图均可）           │
│  · 卖点描述文本（如 "304不锈钢，大容量1.5L，一键开盖"）     │
├─────────────────────────────────────────────────────────┤
│                   AuroraVision AI                        │
│  · Qwen-VL 分析商品 → 品类/风格/配色                      │
│  · 智能生成 5 套主图方案 + 详情页结构 + 视频脚本            │
│  · 通义万相并发生图 → 实时推送前端                          │
├─────────────────────────────────────────────────────────┤
│                     平台输出                              │
│  · 5 张电商主图（不同风格/场景）                           │
│  · 详情页长图组（首屏 + 卖点模块 + 参数 + 场景）            │
│  · 15-30 秒商品短视频脚本（图片动效 + 配音 + 字幕）         │
└─────────────────────────────────────────────────────────┘
```

---

## 核心功能

### 🖼️ 电商主图生成

一次生成 **5 套不同风格方案**，覆盖主流电商视觉需求：

| 风格 | 适用场景 | 特点 |
|------|---------|------|
| 简约白底 | 通用 / 3C / 家居 | 干净利落，突出商品本身质感 |
| 场景化 | 食品 / 家居 / 母婴 | 融入生活场景，沉浸式购买体验 |
| 促销风 | 大促 / 直播 / 活动 | 鲜明配色，强视觉冲击力 |
| 轻奢感 | 美妆 / 珠宝 / 礼品 | 暗色调，凸显品牌格调 |
| 情感化 | 服饰 / 饰品 / 送礼 | 温馨治愈，走心文案 |

支持多平台尺寸：淘宝 800×800、拼多多 750×1000、自定义尺寸。

### 📄 详情页智能编排

AI 自动规划详情页结构并生成各模块内容：

```
首屏大图（品牌调性 + 核心卖点）
    ↓
卖点模块 × 2-3（每个卖点配图 + 文案）
    ↓
参数规格表（AI 结构化提取）
    ↓
使用场景 × 1-2（场景图 + 情境文案）
```

### 🎬 商品短视频

基于已生成素材，AI 自动生成 15-30 秒分镜脚本：

- 每个镜头包含：素材选择、动效类型、画面文字、配音文本、时长
- 支持的动效：zoom_in / zoom_out / pan_left / pan_right / fade_in / fade_out
- 视频渲染 API（可灵/Kling）接口已预留

### ✏️ 图片编辑器

基于 Fabric.js 的在线编辑器，支持对生成结果进行二次加工：

- 拖拽调整商品位置和大小
- 修改文案内容、字体、颜色
- 添加矩形、圆形、线条等形状
- 添加促销标签 / 水印
- 导出高清 PNG 下载

### 👤 用户系统 & 积分

- 手机号 + 密码注册登录，JWT Token 认证
- 注册即送 **50 积分**，每次生成消耗 **5 积分**
- 完整的积分流水记录
- 管理员账号可配置超大积分额度

---

## 系统架构

```
                                ┌─────────────┐
                                │   Browser    │
                                └──────┬───────┘
                                       │ HTTP / WebSocket
                                       ▼
┌──────────────────────────────────────────────────────────┐
│                      Nginx :80                           │
│  /api/* → Backend    /ws/* → Backend    /* → Frontend    │
└───────────┬──────────────────┬──────────────┬────────────┘
            │                  │              │
            ▼                  ▼              ▼
    ┌───────────────┐  ┌──────────────┐  ┌──────────┐
    │  FastAPI :8000 │  │  FastAPI WS  │  │ Next.js  │
    │  REST API      │  │  实时进度推送  │  │  :3000   │
    └───────┬────────┘  └──────┬───────┘  └──────────┘
            │                  │
            ▼                  ▼
    ┌─────────────────────────────────┐
    │         Task Worker             │
    │  · 商品理解 (Qwen-VL)           │
    │  · 方案策划 (Qwen-max)          │
    │  · 图片生成 (通义万相)           │
    │  · 视频脚本 (Qwen-max)          │
    └───────────┬─────────────────────┘
                │
        ┌───────┼───────┐
        ▼       ▼       ▼
    ┌──────┐ ┌──────┐ ┌──────────┐
    │SQLite│ │Redis │ │DashScope │
    │  DB  │ │Cache │ │  AI API  │
    └──────┘ └──────┘ └──────────┘
```

---

## 技术栈详解

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| Next.js | 14.1 | React 全栈框架，App Router + SSR |
| TypeScript | 5.3 | 类型安全 |
| Tailwind CSS | 3.4 | 原子化 CSS，自定义 Aurora 渐变主题 |
| Fabric.js | 5.3 | Canvas 图片编辑器（CDN 加载） |
| Zustand | 4.5 | 轻量状态管理（Auth Store） |
| Axios | 1.6 | HTTP 客户端，统一拦截器 |
| react-dropzone | 14.2 | 拖拽上传组件 |
| react-hot-toast | 2.4 | Toast 通知 |
| Lucide React | 0.312 | 图标库 |

### 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| FastAPI | 0.109 | 异步 Web 框架 |
| SQLAlchemy | 2.0 | ORM，异步支持 |
| aiosqlite | 0.19 | SQLite 异步驱动 |
| python-jose | 3.3 | JWT Token 生成/验证 |
| passlib + bcrypt | 1.7 | 密码哈希 |
| DashScope SDK | 1.14 | 阿里云 AI 模型调用 |
| Redis | 5.0 | 缓存 + WebSocket pub/sub |
| Pillow | 10.2 | 图片处理 |
| aiofiles | 23.2 | 异步文件操作 |

### 工程化

| 技术 | 用途 |
|------|------|
| pnpm Workspace | Monorepo 包管理，多端共享代码 |
| Turborepo | 构建编排，增量构建缓存 |
| Docker Compose | 容器化部署，4 个服务编排 |
| Nginx | 反向代理，静态资源缓存 |

---

## 项目结构

```
AuroraVision/
│
├── packages/                          # 前端 Monorepo
│   ├── shared/                        # 🔗 多端共享包 @auroravision/shared
│   │   ├── types/index.ts             #    TypeScript 类型定义（User/Task/API）
│   │   ├── api/index.ts               #    统一 API Client 工厂函数
│   │   ├── hooks/index.ts             #    Auth Store 工厂（各端注入存储）
│   │   ├── utils/index.ts             #    工具函数 + 常量（风格/平台/积分）
│   │   ├── package.json
│   │   └── tsconfig.json
│   │
│   ├── web/                           # 🌐 Next.js Web 端 @auroravision/web
│   │   ├── src/
│   │   │   ├── app/                   #    App Router 页面（9 个路由）
│   │   │   │   ├── page.tsx           #    首页 Landing
│   │   │   │   ├── login/             #    登录
│   │   │   │   ├── register/          #    注册
│   │   │   │   ├── generate/          #    ★ 核心生成页
│   │   │   │   ├── result/[taskId]/   #    生成结果页
│   │   │   │   ├── editor/[imageId]/  #    图片编辑器
│   │   │   │   ├── templates/         #    模板市场
│   │   │   │   └── dashboard/         #    用户中心 / 历史 / 积分
│   │   │   ├── components/Header.tsx  #    全局导航栏
│   │   │   └── lib/                   #    Web 专属 API Client + Store
│   │   ├── Dockerfile
│   │   ├── next.config.js
│   │   ├── tailwind.config.ts         #    Aurora 渐变主题配置
│   │   └── package.json
│   │
│   └── miniprogram/                   # 📱 小程序端（v0.3 预留）
│
├── backend/                           # 🐍 FastAPI 后端
│   ├── app/
│   │   ├── main.py                    #    入口：CORS + 静态文件 + WebSocket
│   │   ├── config.py                  #    Pydantic Settings 配置
│   │   ├── database.py                #    SQLAlchemy 异步引擎 + Session
│   │   ├── models.py                  #    数据模型（User / Task / CreditLog）
│   │   ├── auth.py                    #    JWT 认证（密码哈希 / Token / 中间件）
│   │   │
│   │   ├── api/                       #    路由层
│   │   │   ├── auth.py                #    POST /register, /login, GET /me
│   │   │   ├── upload.py              #    POST /upload（图片上传）
│   │   │   ├── generate.py            #    POST /generate（创建生成任务）
│   │   │   ├── tasks.py               #    GET /tasks/:id（查询任务）
│   │   │   ├── history.py             #    GET /history（历史列表）
│   │   │   └── editor.py              #    POST /editor/save
│   │   │
│   │   ├── ai/                        #    AI Provider 抽象层
│   │   │   ├── ai_provider.py         #    ABC 基类（understand / generate_image / text / video）
│   │   │   └── qwen_provider.py       #    通义千问实现（VL + Max + 万相）
│   │   │
│   │   ├── services/                  #    业务逻辑层
│   │   │   ├── image_gen.py           #    主图生成（商品理解 → 5 方案 → 并发生图）
│   │   │   ├── detail_gen.py          #    详情页生成（结构规划 → 模块并行）
│   │   │   └── video_gen.py           #    视频生成（分镜脚本）
│   │   │
│   │   └── workers/                   #    异步任务
│   │       └── task_worker.py         #    后台生成 Worker（可扩展为 Celery）
│   │
│   ├── requirements.txt
│   └── Dockerfile
│
├── nginx/
│   └── nginx.conf                     # 反向代理（API → Backend, 其余 → Web）
│
├── docker-compose.yml                 # 服务编排（Nginx + Web + Backend + Redis）
├── deploy.sh                          # 🚀 一键部署脚本
├── .env.example                       # 环境变量模板
├── package.json                       # Monorepo 根配置
├── pnpm-workspace.yaml                # pnpm 工作区
└── turbo.json                         # Turborepo 构建管道
```

---

## 快速开始

### 30 秒体验

```bash
git clone https://github.com/gobs-code/AuroraVision.git
cd AuroraVision
cp .env.example .env
vim .env                  # 填入 QWEN_API_KEY
bash deploy.sh            # 一键部署
# 访问 http://localhost
```

---

## 一键部署

### 前置条件

| 条件 | 最低要求 |
|------|---------|
| 操作系统 | Linux（Ubuntu 20.04+ / CentOS 7+ / Debian 11+） |
| Docker | 20.10+ |
| Docker Compose | v2.0+（或 docker-compose 1.29+） |
| 内存 | 2GB+（推荐 4GB） |
| 磁盘 | 10GB+ 可用空间 |
| 网络 | 能访问阿里云 DashScope API |

### 获取 API Key

1. 访问 [阿里云 DashScope 控制台](https://dashscope.console.aliyun.com/)
2. 注册/登录阿里云账号
3. 开通 DashScope 服务（有免费额度）
4. 在「API-KEY 管理」中创建 Key
5. 需要开通的模型：`qwen-vl-max`、`qwen-max`、`wanx-v1`

### 部署步骤

```bash
# 1. 克隆项目
git clone https://github.com/gobs-code/AuroraVision.git
cd AuroraVision

# 2. 配置环境变量
cp .env.example .env
vim .env
# 必填项：
#   QWEN_API_KEY=sk-xxxxxxxxxxxxxxxx
#   SECRET_KEY=your-random-secret-key

# 3. 一键部署
bash deploy.sh
```

**deploy.sh** 脚本自动执行流程：

```
检查 Docker 环境 → 验证 .env 配置 → 并行构建镜像
→ 停止旧容器 → 启动全部服务 → 等待健康检查通过
→ 输出访问地址和管理命令
```

### 服务组成

```
docker-compose.yml
├── nginx       反向代理      :80  → 对外暴露
├── web         Next.js 前端   :3000
├── backend     FastAPI 后端   :8000
└── redis       缓存           :6379
```

### 运维命令

```bash
# 查看所有服务状态
docker compose ps

# 实时查看日志（所有服务）
docker compose logs -f

# 只看后端日志
docker compose logs -f backend

# 重启某个服务
docker compose restart backend

# 停止所有服务
docker compose down

# 更新代码并重新部署
git pull && bash deploy.sh

# 清理旧镜像（释放磁盘空间）
docker image prune -f
```

---

## 本地开发

### 环境准备

```bash
# Node.js 20+ & pnpm
node -v      # >= 20.0.0
pnpm -v      # >= 8.0.0

# Python 3.11+
python3 -V   # >= 3.11

# Redis（可选，本地开发可不启动）
redis-server
```

### 后端

```bash
cd backend

# 创建虚拟环境（推荐）
python3 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp ../.env.example .env
vim .env  # 填入 QWEN_API_KEY

# 启动（热重载）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 访问 API 文档
open http://localhost:8000/docs
```

### 前端

```bash
# 在项目根目录
pnpm install              # 安装所有依赖（shared + web）

pnpm dev:web              # 启动 Web 开发服务器（:3000）
# 或
pnpm dev                  # 启动所有包的 dev（Turborepo 编排）
```

### 开发时的请求代理

前端 `next.config.js` 已配置 rewrite，开发时 `/api/*` 请求自动代理到 `http://localhost:8000`。

---

## API 文档

后端启动后访问 `http://localhost:8000/docs` 查看 Swagger UI 完整文档。

### 认证相关

#### 注册

```http
POST /api/auth/register
Content-Type: application/json

{
  "phone": "13800138000",
  "password": "123456",
  "nickname": "测试用户"       // 可选
}
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "phone": "13800138000",
    "nickname": "测试用户",
    "credits": 50
  }
}
```

#### 登录

```http
POST /api/auth/login
Content-Type: application/json

{
  "phone": "13800138000",
  "password": "123456"
}
```

#### 获取当前用户

```http
GET /api/auth/me
Authorization: Bearer <token>
```

### 文件上传

```http
POST /api/upload
Authorization: Bearer <token>
Content-Type: multipart/form-data

file: <binary>     // JPG/PNG/WebP，最大 10MB
```

```json
{
  "file_id": "uuid",
  "url": "/api/files/{user_id}/{filename}",
  "filename": "uuid.jpg"
}
```

### 生成任务

#### 创建任务

```http
POST /api/generate
Authorization: Bearer <token>
Content-Type: application/json

{
  "images": ["/api/files/xxx/yyy.jpg"],
  "selling_points": "304不锈钢，大容量1.5L，一键开盖",
  "style": "简约白底",                    // 简约白底|场景化|促销风|轻奢感
  "platform": "淘宝800×800",              // 淘宝800×800|拼多多750×1000|自定义
  "output_types": ["main_image", "detail_page", "video"]
}
```

```json
{
  "task_id": "uuid"
}
```

#### 查询任务

```http
GET /api/tasks/{task_id}
Authorization: Bearer <token>
```

```json
{
  "id": "uuid",
  "status": "processing",        // pending | processing | success | failed
  "progress": 45,                // 0-100
  "results": {
    "main_images": [
      {
        "scheme_name": "简约白底",
        "style": "简约",
        "description": "白色背景突出商品",
        "text_overlay": "品质之选",
        "url": "https://..."
      }
    ],
    "detail_pages": [...],
    "video": { "script": {...}, "video_url": "" }
  }
}
```

#### WebSocket 实时进度

```javascript
const ws = new WebSocket('ws://localhost/ws/tasks/{task_id}');
ws.onmessage = (e) => {
  const { progress, message, status } = JSON.parse(e.data);
  // progress: 0-100
  // message: "正在分析商品..."
  // status: "success" | "failed" (仅完成时)
};
```

### 历史记录

```http
GET /api/history?page=1&page_size=20
Authorization: Bearer <token>
```

### 编辑器保存

```http
POST /api/editor/save
Authorization: Bearer <token>
Content-Type: application/json

{
  "image_data": "data:image/png;base64,...",
  "task_id": "uuid"
}
```

---

## 核心流程

### 主图生成流程

```
用户上传图片 + 输入卖点
         │
         ▼
┌─────────────────────────────────────┐
│  Qwen-VL 商品理解                    │
│  输入: 商品图片 + 卖点文本            │
│  输出: 品类/风格/配色 + 5 套方案 JSON  │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│  通义万相 并发生图（5 次）            │
│  每完成一张 → WebSocket 实时推送前端  │
│  进度: 10% → 30% → 50% → 70% → 90% │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│  前端展示 5 张主图                    │
│  支持: 下载 / 编辑 / 重新生成         │
└─────────────────────────────────────┘
```

### 详情页生成流程

```
复用主图阶段的商品理解结果
         │
         ▼
Qwen-max 规划详情页结构（首屏 + N 个卖点 + 参数 + 场景）
         │
         ▼
各模块并行生成：
  ├── 首屏大图     → 万相生图
  ├── 卖点模块 ×3  → 万相生图 + Qwen 文案
  ├── 参数表格     → Qwen 结构化提取
  └── 场景模块 ×2  → 万相生图
         │
         ▼
输出详情页模块组（可逐模块预览和下载）
```

---

## AI 模型调用

### Provider 抽象

项目通过抽象基类 `AIProvider` 解耦 AI 能力，后续切换模型只需新增实现类：

```python
class AIProvider(ABC):
    async def understand_product(images, text) -> dict     # 商品理解
    async def generate_image(prompt, ref) -> str            # 图片生成
    async def generate_text(prompt) -> str                  # 文案生成
    async def plan_detail_page(info, points) -> dict        # 详情页规划
    async def generate_video_script(info, images) -> dict   # 视频脚本

class QwenProvider(AIProvider): ...    # 当前使用（通义千问 + 万相）
class GeminiProvider(AIProvider): ...  # 可扩展
class OpenAIProvider(AIProvider): ...  # 可扩展
```

### 模型使用明细

| 模型 | API 标识 | 用途 | 调用时机 |
|------|---------|------|---------|
| 通义千问 VL | `qwen-vl-max` | 多模态商品理解 | 上传后首次分析 |
| 通义千问 | `qwen-max` | 文案/结构/脚本生成 | 详情页规划、视频脚本 |
| 通义万相 | `wanx-v1` | AI 生图 | 主图和详情页配图 |

---

## 页面路由

| 路径 | 页面 | 认证 | 说明 |
|------|------|------|------|
| `/` | 首页 Landing | 否 | 产品介绍 + CTA |
| `/login` | 登录 | 否 | 手机号 + 密码 |
| `/register` | 注册 | 否 | 注册送 50 积分 |
| `/generate` | **核心生成页** | 是 | 上传 + 卖点 + 选项 |
| `/result/:taskId` | 生成结果 | 是 | 主图/详情页/视频 Tab |
| `/editor/:imageId` | 图片编辑器 | 是 | Fabric.js 画布 |
| `/templates` | 模板市场 | 否 | 预设风格模板 |
| `/dashboard` | 用户中心 | 是 | 概览 |
| `/dashboard/history` | 生成历史 | 是 | 列表 + 分页 |
| `/dashboard/billing` | 积分账单 | 是 | 余额 + 消费记录 |

---

## 数据模型

### users 用户表

```sql
id              VARCHAR(36)   PRIMARY KEY
phone           VARCHAR(20)   UNIQUE NOT NULL
password_hash   VARCHAR(128)  NOT NULL
nickname        VARCHAR(50)
avatar          VARCHAR(500)
credits         INTEGER       DEFAULT 50
created_at      DATETIME
```

### tasks 生成任务表

```sql
id              VARCHAR(36)   PRIMARY KEY
user_id         VARCHAR(36)   FOREIGN KEY → users.id
status          VARCHAR(20)   -- pending / processing / success / failed
progress        INTEGER       -- 0-100
input_images    JSON          -- ["/api/files/..."]
selling_points  TEXT
style           VARCHAR(50)
platform        VARCHAR(50)
output_types    JSON          -- ["main_image", "detail_page", "video"]
results         JSON          -- { main_images, detail_pages, video }
credits_cost    INTEGER
created_at      DATETIME
completed_at    DATETIME
```

### credit_logs 积分流水表

```sql
id              VARCHAR(36)   PRIMARY KEY
user_id         VARCHAR(36)   FOREIGN KEY → users.id
amount          INTEGER       -- 正数增加，负数扣减
reason          VARCHAR(200)
task_id         VARCHAR(36)
created_at      DATETIME
```

---

## 配置说明

### 环境变量

| 变量 | 说明 | 必填 | 默认值 |
|------|------|------|--------|
| `QWEN_API_KEY` | 阿里云 DashScope API Key | ✅ | — |
| `SECRET_KEY` | JWT 签名密钥（随机字符串） | ✅ | — |
| `SITE_URL` | 站点访问地址 | 否 | `http://localhost` |
| `ADMIN_PHONE` | 管理员手机号 | 否 | `13800138000` |
| `ADMIN_CREDITS` | 管理员初始积分 | 否 | `9999` |
| `DATABASE_URL` | 数据库连接串 | 否 | `sqlite+aiosqlite:///./auroravision.db` |
| `REDIS_URL` | Redis 连接串 | 否 | `redis://localhost:6379/0` |
| `QWEN_VL_MODEL` | 视觉模型标识 | 否 | `qwen-vl-max` |
| `QWEN_TEXT_MODEL` | 文本模型标识 | 否 | `qwen-max` |
| `WANX_MODEL` | 生图模型标识 | 否 | `wanx-v1` |
| `MAX_UPLOAD_SIZE` | 上传文件大小限制（字节） | 否 | `10485760`（10MB） |

### Monorepo 包说明

| 包名 | 路径 | 说明 |
|------|------|------|
| `@auroravision/shared` | `packages/shared` | 共享类型/API/Hooks/工具函数 |
| `@auroravision/web` | `packages/web` | Web 端 Next.js 应用 |

---

## 常见问题

<details>
<summary><b>部署后访问白屏或 502？</b></summary>

查看服务是否全部启动：
```bash
docker compose ps
```
如果 web 或 backend 状态异常，查看日志：
```bash
docker compose logs web
docker compose logs backend
```
常见原因：端口被占用、内存不足、镜像构建失败。
</details>

<details>
<summary><b>AI 生成失败或超时？</b></summary>

1. 确认 `QWEN_API_KEY` 是否正确
2. 确认服务器能访问 `dashscope.aliyuncs.com`
3. 确认 DashScope 账号有足够额度
4. 查看后端日志获取详细错误信息：`docker compose logs -f backend`
</details>

<details>
<summary><b>如何切换到其他 AI 模型？</b></summary>

1. 在 `backend/app/ai/` 下新建 Provider（如 `openai_provider.py`）
2. 实现 `AIProvider` 基类的所有方法
3. 在 `workers/task_worker.py` 中替换 `QwenProvider()` 为新 Provider
4. 更新 `.env` 中的相关配置
</details>

<details>
<summary><b>如何增加新的风格模板？</b></summary>

1. 前端：编辑 `packages/shared/utils/index.ts` 的 `STYLES` 常量
2. 前端：编辑 `packages/web/src/app/templates/page.tsx` 添加模板卡片
3. 后端：`qwen_provider.py` 的 `_fallback_analysis()` 中添加对应风格的 fallback prompt
</details>

<details>
<summary><b>如何将数据库切换为 PostgreSQL？</b></summary>

1. 安装异步驱动：`pip install asyncpg`
2. 修改 `.env`：`DATABASE_URL=postgresql+asyncpg://user:pass@host/db`
3. 无需修改 ORM 代码，SQLAlchemy 自动适配
</details>

---

## 迭代路线

```
v0.1  ✅ Web 端完整功能上线
         · 主图 + 详情页 + 视频生成
         · Fabric.js 图片编辑器
         · 用户系统 + 积分
         · Docker 一键部署

v0.2  🔜 体验打磨
         · 模板市场（预设风格模板 + 行业模板）
         · 批量生成（多个商品队列处理）
         · 生成质量优化（Prompt 迭代 + 多轮优化）
         · 图片超分辨率

v0.3  📱 小程序端
         · Taro 跨端开发
         · 复用 @auroravision/shared 共享层
         · 微信支付接入

v0.4  📲 App 端
         · React Native
         · 离线缓存 + 推送通知

v1.0  💰 商业化
         · 付费订阅（基础版/专业版/企业版）
         · API 开放平台
         · 电商平台一键发布（淘宝/拼多多/抖音）
         · 多语言支持
```

---

## 贡献指南

1. Fork 本项目
2. 创建特性分支：`git checkout -b feat/your-feature`
3. 提交更改：`git commit -m 'feat: add some feature'`
4. 推送分支：`git push origin feat/your-feature`
5. 提交 Pull Request

### Commit 规范

```
feat:     新功能
fix:      Bug 修复
docs:     文档更新
style:    代码格式（不影响功能）
refactor: 重构
perf:     性能优化
test:     测试
chore:    构建/工具变动
```

---

## License

[MIT](LICENSE) © 2024 AuroraVision

---

<p align="center">
  <sub>Built with ❤️ and AI</sub>
</p>
