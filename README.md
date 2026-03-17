<p align="center">
  <img src="https://img.shields.io/badge/AuroraVision-v0.3-blueviolet?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiPjxwYXRoIGQ9Im0xMiAzLTEuOTEyIDUuODEzYTIgMiAwIDAgMS0xLjI3NSAxLjI3NUwzIDEybDUuODEzIDEuOTEyYTIgMiAwIDAgMSAxLjI3NSAxLjI3NUwxMiAyMWwxLjkxMi01LjgxM2EyIDIgMCAwIDEgMS4yNzUtMS4yNzVMMjEgMTJsLTUuODEzLTEuOTEyYTIgMiAwIDAgMS0xLjI3NS0xLjI3NUwxMiAzWiIvPjwvc3ZnPg==" alt="AuroraVision" />
</p>

<h1 align="center">AuroraVision</h1>
<h3 align="center">AI 商品视频生成平台 | AI Product Video Generation Platform</h3>

<p align="center">
  <a href="#中文文档">中文</a> | <a href="#english-documentation">English</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-14-black?logo=next.js" alt="Next.js" />
  <img src="https://img.shields.io/badge/FastAPI-0.109-009688?logo=fastapi" alt="FastAPI" />
  <img src="https://img.shields.io/badge/TypeScript-5.3-3178c6?logo=typescript" alt="TypeScript" />
  <img src="https://img.shields.io/badge/WeChat-MiniProgram-07c160?logo=wechat" alt="WeChat" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ed?logo=docker" alt="Docker" />
  <img src="https://img.shields.io/badge/Qwen-VL_&_Max-ff6a00" alt="Qwen" />
  <img src="https://img.shields.io/badge/Volcengine-Ark_API-blue" alt="Volcengine" />
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT" />
</p>

---

# 中文文档

## 产品介绍

AuroraVision 是一个 **AI 商品视频生成平台**，面向电商卖家。上传商品图片，AI 自动生成商品短视频、电商主图和详情页。

核心采用 **Aurora Engine 多智能体系统**，通过 Director→Asset→Critic 闭环架构，多个 AI Agent 协同工作、自动评审、策略调整、审美自进化，持续提升生成质量。

```
+-------------------------------------------------------+
|                      用户输入                           |
|  - 1-5 张商品图（实拍 / 白底 / 参考图）                 |
|  - 卖点描述 + 风格选择 + 目标平台                       |
+-------------------------------------------------------+
|               Aurora Engine（多智能体）                  |
|                                                        |
|   +----------+    +----------+    +----------+         |
|   | Director |---->|  Asset   |---->|  Critic  |        |
|   | (策划)    |<----|  (生成)  |<----|  (评审)   |        |
|   +----------+    +----------+    +----------+         |
|        |                                ^              |
|        v                                |              |
|   +----------+                   +----------+          |
|   |  Memory  |                   |  Tools   |          |
|   | (进化)    |                   |(自发现)   |          |
|   +----------+                   +----------+          |
+-------------------------------------------------------+
|                      输出                               |
|  - 🎬 商品短视频（15-30秒，多种风格）                    |
|  - 🖼 电商主图（6张，5种风格 × 9平台适配）               |
|  - 📄 详情页模块（首屏+卖点+参数+场景）                  |
+-------------------------------------------------------+
```

---

## 核心功能

### 🎬 商品短视频生成（核心能力）

上传商品图片，AI 自动生成 15-30 秒商品展示视频：

| 视频风格 | 描述 | 结构 |
|---------|------|------|
| 产品展示 | 纯视觉冲击力 | 远景→特写→远景 三幕式 |
| 场景化叙事 | 场景驱动 | 钩子→展示→主视觉 |
| 促销快节奏 | 大促引流 | 高节奏剪辑 + 大字幕 |
| 口播种草 | AI 数字人讲解 | 介绍→演示→推荐 |
| 开箱测评 | 模拟开箱体验 | 包装→开启→产品展示 |

支持平台：抖音 / 快手 / 小红书 / 视频号 / YouTube

### 🖼 电商主图生成

6 套不同风格方案，配合 **PromptEngine** 精确映射：

| 风格 | 适用品类 | Prompt 映射 |
|------|---------|------------|
| 简约白底 | 通用/3C/家居 | 纯白背景、柔和均匀光、商品占比80% |
| 场景化 | 食品/家居/母婴 | 自然环境、暖色日光、6:4商品场景比 |
| 轻奢感 | 美妆/珠宝 | 大理石/丝绸、戏剧侧光、黑金色系 |
| 渐变 | 数码/玩具 | 平滑渐变背景、均匀照明、悬浮效果 |
| 清新自然 | 食品/母婴/护理 | 绿植/木质、明亮通透、鼠尾草绿色系 |

**9大平台**：淘宝、天猫、京东、拼多多、抖音、小红书、快手、1688、Amazon

### 📄 详情页智能编排

AI 自动规划并生成：首屏大图 → 卖点模块 → 参数规格 → 使用场景

### 在线编辑器

基于 Fabric.js 的画布编辑器：拖拽、文字、图形、水印、高清导出

---

## 多智能体系统

### Director Agent（导演）
- **模型**: Qwen-VL-Max + Qwen-Max
- **职责**: 产品分析、生成策略规划、失败调整
- **自进化**: 融入 Memory Agent 的历史高分经验

### Asset Agent（资产生成）
- **模型**: Volcengine Ark (doubao-seedream-4-0) + Jimeng Ti2V
- **职责**: 图片/视频/详情页生成执行
- **流水线**: 图生图、视频生成、白底合成

### Critic Agent（评审）
- **模型**: Qwen-VL-Max
- **职责**: 单图质检 + 批次多样性 + 整体美学评审
- **评分**: 像素级(40%) + VL语义(60%) 双评分

### Memory Agent（记忆）
- **存储**: SQLite `generation_records` 表
- **职责**: 记录 prompt+评分 → 回忆高分经验 → 自进化
- **回忆**: 同品类+风格的高分 prompt 关键词注入 Director

### 工具注册表
- **7大工具类别**: 分析 / 生成 / 评估 / 优化 / 搜索
- **自动发现**: 按任务类型+预算+品类选择最优工具组合
- **搜索增强**: Qwen-Max 电商趋势分析（零额外 API 成本）

### 闭环流程

```
第1轮:
  Director.plan()           --> 产品分析 + 策略
  Asset.generate_images()   --> 生成6张图（PromptEngine 精修）
  Critic.evaluate()         --> 批次评审 + 美学评分

  评分 >= 阈值 --> Memory.record() --> 完成
  评分 < 阈值  --> 进入第2轮

第2轮:
  Director.adjust()         --> 根据 Critic 反馈改进低分方案
  Asset.generate_images()   --> 重新生成
  Memory.record()           --> 记录经验 --> 完成
```

---

## 系统架构

```
+------------------+     +------------------+
|    浏览器 Web      |     |   微信小程序       |
|   (Next.js 14)    |     | (原生 WXML/WXSS) |
+--------+---------+     +--------+---------+
         |                        |
         +-------+    +-----------+
                 |    |
                 v    v
+----------------------------------------------------------+
|                      Nginx :80 / :443                     |
|  /api/* -> Backend    /ws/* -> Backend    /* -> Web        |
+----------+-----------------------+---------------+--------+
           |                       |               |
           v                       v               v
   +----------------+  +---------------+  +-----------+
   |  FastAPI :8000  |  |  FastAPI WS   |  | Next.js   |
   |  REST API       |  |  实时推送      |  |  :3000    |
   +--------+--------+  +-------+-------+  +-----------+
            |                    |
            v                    v
   +----------------------------------------------+
   |         Aurora Engine（多智能体）               |
   |                                              |
   |  +----------+  +----------+  +----------+   |
   |  | Director |->|  Asset   |->|  Critic  |   |
   |  | Agent    |  | Agent    |  | Agent    |   |
   |  | (Qwen-VL)|<-| (Ark/   |<-| (Qwen-VL)|   |
   |  +-----+----+  | Jimeng) |  +----------+   |
   |        |        +----------+                 |
   |  +-----v----+  +----------+                  |
   |  | Memory   |  | ToolReg  |                  |
   |  | Agent    |  | (Discover)|                 |
   |  +----------+  +----------+                  |
   |                                              |
   |  Services:                                   |
   |  - PromptEngine (风格/平台/品类映射)           |
   |  - QualityCritic (像素+VL双评分)              |
   |  - ImageGen / VideoGen / DetailGen           |
   +----------+-----------------------------------+
              |
      +-------+-------+----------+
      v       v       v          v
  +------+ +------+ +--------+ +----------+
  |SQLite| |Redis | |DashScope| |Volcengine|
  |  DB  | |Cache | |Qwen API | | Ark API  |
  +------+ +------+ +---------+ +----------+
```

---

## 技术栈

### 前端
| 技术 | 用途 |
|------|------|
| Next.js 14 | App Router + SSR |
| TypeScript 5.3 | 类型安全 |
| Tailwind CSS 3.4 | 原子化CSS，Aurora渐变主题 |
| Zustand | 轻量状态管理 |
| Fabric.js | 画布图片编辑器 |
| 微信小程序（原生） | 移动端小程序 |

### 后端
| 技术 | 用途 |
|------|------|
| FastAPI 0.109 | 异步Web框架 |
| SQLAlchemy 2.0 | ORM + 异步支持 |
| DashScope SDK | Qwen-VL / Qwen-Max AI调用 |
| Volcengine Ark API v3 | doubao-seedream-4-0 图生图 |
| Jimeng Ti2V API | 商品视频生成 |
| Pillow + NumPy | 图像处理 + 质量分析 |
| rembg | AI背景去除 |

### 多智能体框架（纯Python，零额外依赖）
| 模块 | 用途 |
|------|------|
| Director Agent | Qwen-VL策划 + 策略调整 |
| Asset Agent | 封装Ark/Jimeng生成 |
| Critic Agent | 像素+VL双质检 + 批次美学评审 |
| Memory Agent | 通过生成历史实现审美自进化 |
| Tool Registry | 7类工具自动发现 + 成本估算 |
| PromptEngine | 5风格 × 9平台 × 6品类映射 |
| QualityCritic | 像素(40%) + Qwen-VL(60%)双评分 |

---

## 项目结构

```
AuroraVision/
|
+-- packages/                           # 前端 Monorepo
|   +-- shared/                         # 共享类型/API/hooks/工具
|   +-- web/                            # Next.js Web 应用
|   |   +-- src/app/                    # App Router（9个路由）
|   |   +-- src/components/             # Header、ActiveTaskGuard等
|   +-- miniprogram/                    # 微信小程序（原生）
|       +-- pages/                      # generate/result/index/profile
|       +-- utils/                      # API/认证/工具函数
|
+-- frontend/                           # 旧版 Web 前端（兼容保留）
|
+-- backend/                            # FastAPI 后端
|   +-- app/
|   |   +-- agents/                     # 多智能体框架（Aurora Engine）
|   |   |   +-- base.py                # AgentRole / PipelineContext
|   |   |   +-- director.py            # Director Agent
|   |   |   +-- asset.py               # Asset Agent
|   |   |   +-- critic.py              # Critic Agent
|   |   |   +-- memory.py              # Memory Agent
|   |   |   +-- tools.py               # ToolRegistry
|   |   |   +-- pipeline.py            # 编排引擎
|   |   |
|   |   +-- services/                  # 业务逻辑
|   |   |   +-- prompt_engine.py       # 风格/平台/品类 prompt映射
|   |   |   +-- quality_critic.py      # 像素+VL双质检
|   |   |   +-- image_gen.py           # 主图生成 + 质量重试
|   |   |   +-- video_gen.py           # 视频生成 + 动态prompt
|   |   |   +-- volcengine_image.py    # Volcengine Ark API v3
|   |   |   +-- volcengine_video.py    # Jimeng Ti2V API
|   |   |
|   |   +-- ai/                        # AI Provider 抽象
|   |   +-- api/                       # API 路由
|   |   +-- workers/                   # 任务工作器
|   |   +-- knowledge/                 # 电商方法论知识库
|   |   +-- models.py                  # User/Task/CreditLog/GenerationRecord
|   |   +-- config.py                  # 配置
|
+-- nginx/nginx.conf
+-- docker-compose.yml
+-- deploy.sh                          # 一键部署脚本
```

---

## 快速开始

```bash
git clone https://github.com/gobs-code/AuroraVision.git
cd AuroraVision
cp .env.example .env
vim .env                  # 设置 QWEN_API_KEY + ARK_API_KEY
bash deploy.sh
# 访问 http://localhost
```

---

## 部署

### 前置要求

| 要求 | 最低版本 |
|------|---------|
| Docker | 20.10+ |
| Docker Compose | v2.0+ |
| 内存 | 4GB+ |
| 网络 | 能访问 DashScope + Volcengine API |

### API Key 配置

| API | 来源 | 用途 |
|-----|------|------|
| `QWEN_API_KEY` | [DashScope控制台](https://dashscope.console.aliyun.com/) | Qwen-VL 分析 + Qwen-Max 文本 |
| `ARK_API_KEY` | [火山方舟控制台](https://console.volcengine.com/ark) | doubao-seedream-4-0 图片生成 |
| `VOLCENGINE_ACCESS_KEY_ID/SECRET` | [火山引擎IAM](https://console.volcengine.com/iam) | Jimeng Ti2V 视频（可选） |

### 配置项

| 配置 | 默认值 | 说明 |
|------|-------|------|
| `USE_AGENT_PIPELINE` | `True` | 启用Agent闭环（False=传统线性模式） |
| `PIPELINE_MAX_ROUNDS` | `2` | 最大闭环轮次 |
| `MEMORY_MIN_SCORE` | `0.8` | 记录到记忆的最低分数 |
| `CRITIC_QUALITY_THRESHOLD` | `0.65` | 质检通过阈值 |
| `GENERATE_COST` | `15` | 每次生成消耗积分 |

---

## 技术路线

```
v0.1  ✅ 基础功能
        - 主图 + 详情页 + 视频生成
        - 图片编辑器、用户系统、Docker 部署

v0.2  ✅ Aurora Engine
        Phase 1: PromptEngine + QualityCritic + 增强去重
        Phase 2: 多智能体框架 (Director→Asset→Critic)
        Phase 3: 审美自进化 (Memory) + 工具自发现
        - Volcengine Ark API 图片生成
        - Jimeng Ti2V 视频生成

v0.3  ✅ 视频优先 + 小程序（当前版本）
        - 视频生成为核心定位
        - 微信小程序（原生）
        - 视频风格模板
        - 前端 UI 全面重构

v0.4  计划中 - 商业化
        - 微信支付集成
        - 付费订阅（基础/专业/企业）
        - 开放 API 平台
        - 电商平台直发
```

---

## 许可证

[MIT](LICENSE) (c) 2024 AuroraVision

---
---

# English Documentation

## Overview

AuroraVision is an **AI Product Video Generation Platform** for e-commerce sellers. Upload product images, and AI automatically generates product short videos, hero images, and detail pages.

Built on the **Aurora Engine Multi-Agent System** with a Director→Asset→Critic closed-loop architecture where multiple AI agents collaborate, auto-review, adjust strategies, and evolve aesthetically to continuously improve generation quality.

```
+-------------------------------------------------------+
|                      User Input                        |
|  - 1-5 product images (photos / white-bg / reference)  |
|  - Selling points + style selection + target platform   |
+-------------------------------------------------------+
|               Aurora Engine (Multi-Agent)               |
|                                                        |
|   +----------+    +----------+    +----------+         |
|   | Director |---->|  Asset   |---->|  Critic  |        |
|   | (Plan)   |<----|  (Gen)   |<----|  (Review)|        |
|   +----------+    +----------+    +----------+         |
|        |                                ^              |
|        v                                |              |
|   +----------+                   +----------+          |
|   |  Memory  |                   |  Tools   |          |
|   | (Evolve) |                   |(Discover)|          |
|   +----------+                   +----------+          |
+-------------------------------------------------------+
|                      Output                            |
|  - 🎬 Product video (15-30s, multiple styles)           |
|  - 🖼 Hero images (6 images, 5 styles × 9 platforms)    |
|  - 📄 Detail page modules (hero + selling + specs)      |
+-------------------------------------------------------+
```

---

## Core Features

### 🎬 Product Video Generation (Primary)

Upload product images, AI generates 15-30 second product videos:

| Style | Description | Structure |
|-------|------------|-----------|
| Product Showcase | Pure visual impact | Wide→Close→Wide 3-act |
| Scene Narrative | Scene-driven storytelling | Hook→Showcase→Hero shot |
| Promo Fast-Cut | High-tempo for promotions | Quick cuts + bold titles |
| Talking Head | AI digital presenter | Intro→Demo→Recommend |
| Unboxing | Simulated unbox experience | Package→Open→Product |

Platforms: Douyin / Kuaishou / Xiaohongshu / WeChat Channels / YouTube

### 🖼 Hero Image Generation

6 style variants with **PromptEngine** precise mapping across 5 styles × 9 platforms × 6 categories.

### 📄 Detail Page Generation

AI auto-plans: Hero banner → Selling point modules → Specs table → Scene modules

### Online Editor

Fabric.js canvas editor: drag, text, shapes, watermarks, HD export

---

## Multi-Agent System

| Agent | Model | Role |
|-------|-------|------|
| **Director** | Qwen-VL-Max + Qwen-Max | Product analysis, strategy planning, failure adjustment |
| **Asset** | Volcengine Ark + Jimeng Ti2V | Image/video/detail generation execution |
| **Critic** | Qwen-VL-Max | Per-image quality + batch diversity + aesthetic review |
| **Memory** | SQLite | Records prompt+score → recalls high-scoring experience |
| **Tool Registry** | -- | 7-category tool auto-discovery + cost estimation |

### Closed-Loop Flow

```
Round 1:
  Director.plan()           --> Product analysis + strategy
  Asset.generate_images()   --> Generate 6 images (PromptEngine refined)
  Critic.evaluate()         --> Batch review + aesthetic scoring
  pass → Memory.record() → Done
  fail → Round 2

Round 2:
  Director.adjust()         --> Improve based on Critic feedback
  Asset.generate_images()   --> Regenerate
  Memory.record()           --> Record experience → Done
```

---

## Architecture

```
+------------------+     +------------------+
|    Web Browser    |     | WeChat MiniProg  |
|   (Next.js 14)   |     | (Native WXML)    |
+--------+---------+     +--------+---------+
         |                        |
         +-------+    +-----------+
                 |    |
                 v    v
+----------------------------------------------------------+
|                      Nginx :80 / :443                     |
+----------+-----------------------+---------------+--------+
           |                       |               |
   +----------------+  +---------------+  +-----------+
   |  FastAPI :8000  |  |  WebSocket    |  | Next.js   |
   +--------+--------+  +-------+-------+  +-----------+
            |                    |
            v                    v
   +----------------------------------------------+
   |         Aurora Engine (Multi-Agent)           |
   |  Director -> Asset -> Critic (closed-loop)   |
   |  Memory (self-evolution) + Tools (discovery)  |
   |  PromptEngine + QualityCritic                |
   +----------------------------------------------+
            |
     +------+------+----------+
     v      v      v          v
  SQLite  Redis  DashScope  Volcengine
```

---

## Tech Stack

| Layer | Tech | Purpose |
|-------|------|---------|
| Frontend | Next.js 14, TypeScript, Tailwind CSS | Web app with SSR |
| MiniProgram | Native WeChat (WXML/WXSS) | Mobile mini program |
| Backend | FastAPI, SQLAlchemy, DashScope SDK | REST API + WebSocket |
| AI Models | Qwen-VL, Qwen-Max, Ark, Jimeng Ti2V | Multi-modal AI pipeline |
| Agent Framework | Pure Python (zero extra deps) | Director/Asset/Critic/Memory |
| Infrastructure | Docker Compose, Nginx, Redis | One-click deployment |

---

## Quick Start

```bash
git clone https://github.com/gobs-code/AuroraVision.git
cd AuroraVision
cp .env.example .env
vim .env                  # Set QWEN_API_KEY + ARK_API_KEY
bash deploy.sh
# Visit http://localhost
```

---

## Configuration

| Variable | Description | Required |
|----------|-------------|----------|
| `QWEN_API_KEY` | DashScope API Key | Yes |
| `ARK_API_KEY` | Volcengine Ark API Key | Yes |
| `SECRET_KEY` | JWT signing secret | Yes |
| `VOLCENGINE_ACCESS_KEY_ID` | Volcengine AK (video) | No |
| `USE_AGENT_PIPELINE` | Enable agent closed-loop (default: True) | No |

---

## Roadmap

```
v0.1  ✅ Basic Features — Images, detail pages, video, editor, user system
v0.2  ✅ Aurora Engine — Multi-agent framework, aesthetic self-evolution
v0.3  ✅ Video-First + MiniProgram (Current) — Video as primary, WeChat MP
v0.4  Planned — WeChat Pay, subscriptions, open API, platform publishing
```

---

## License

[MIT](LICENSE) (c) 2024 AuroraVision

---

<p align="center">
  <sub>Built with Multi-Agent AI · 由多智能体 AI 驱动</sub>
</p>
