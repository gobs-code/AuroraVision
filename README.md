# AuroraVision — 电商视觉内容 AI 生成平台

上传商品图片 + 输入卖点描述 → AI 一键生成电商主图、详情页、短视频。

## 功能

- **电商主图生成** — 5 套不同风格方案（简约白底 / 场景化 / 促销风 / 轻奢感 / 情感化）
- **详情页智能编排** — 首屏大图 + 卖点模块 + 参数规格 + 使用场景，自动生成
- **商品短视频** — AI 分镜脚本 + 动效 + 配音文本（视频渲染接口预留）
- **图片编辑器** — Fabric.js 画布，支持文案调整、背景更换、促销标签
- **用户系统** — 注册登录 + 积分管理（注册送 50，每次生成消耗 5）

## 技术栈

```
前端    Next.js 14 + TypeScript + Tailwind CSS + Fabric.js
后端    FastAPI + SQLite + Redis
AI     通义千问 VL（商品理解）+ 通义万相（生图）+ Qwen-max（文案）
部署    Docker Compose（Nginx + Web + Backend + Redis）
架构    pnpm Monorepo + Turborepo
```

## 项目结构

```
AuroraVision/
├── packages/
│   ├── shared/          # 多端共享（类型 / API Client / Auth Store / 工具函数）
│   ├── web/             # Next.js Web 端
│   └── miniprogram/     # 小程序端（预留）
├── backend/
│   ├── app/api/         # 路由层
│   ├── app/services/    # 业务逻辑（主图 / 详情页 / 视频生成）
│   ├── app/ai/          # AI Provider 抽象 + 通义千问实现
│   └── app/workers/     # 异步任务 Worker
├── nginx/               # 反向代理配置
├── docker-compose.yml
├── deploy.sh            # 一键部署脚本
└── turbo.json
```

## 一键部署

### 前置条件

- 服务器已安装 Docker 和 Docker Compose
- 阿里云通义千问 API Key（[申请地址](https://dashscope.console.aliyun.com/)）

### 部署步骤

```bash
git clone https://github.com/gobs-code/AuroraVision.git
cd AuroraVision
cp .env.example .env
# 编辑 .env，填入你的 QWEN_API_KEY
bash deploy.sh
```

脚本会自动完成：环境检查 → 镜像构建 → 服务启动 → 健康检查。

部署完成后访问 `http://你的服务器IP`。

### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `QWEN_API_KEY` | 通义千问 API Key | 必填 |
| `SECRET_KEY` | JWT 签名密钥 | 必填 |
| `SITE_URL` | 站点地址 | `http://localhost` |
| `ADMIN_PHONE` | 管理员手机号 | `13800138000` |
| `ADMIN_CREDITS` | 管理员初始积分 | `9999` |

### 常用命令

```bash
docker compose logs -f          # 查看日志
docker compose restart           # 重启服务
docker compose down              # 停止服务
git pull && bash deploy.sh       # 更新部署
```

## 本地开发

```bash
# 后端
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 前端
pnpm install
pnpm dev:web
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/register` | 注册 |
| POST | `/api/auth/login` | 登录 |
| GET | `/api/auth/me` | 当前用户信息 |
| POST | `/api/upload` | 上传商品图片 |
| POST | `/api/generate` | 提交生成任务 |
| GET | `/api/tasks/:id` | 查询任务状态 |
| WS | `/ws/tasks/:id` | WebSocket 实时进度 |
| GET | `/api/history` | 生成历史 |
| POST | `/api/editor/save` | 保存编辑图片 |

## 迭代路线

- [x] v0.1 — Web 端完整功能 + Docker 部署
- [ ] v0.2 — 模板市场 + 批量生成 + Prompt 优化
- [ ] v0.3 — 小程序端（Taro）
- [ ] v0.4 — App 端（React Native）
- [ ] v1.0 — 商业化（付费订阅 + API 开放平台）

## License

MIT
