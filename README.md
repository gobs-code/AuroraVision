<p align="center">
  <img src="https://img.shields.io/badge/AuroraVision-v0.2-blueviolet?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiPjxwYXRoIGQ9Im0xMiAzLTEuOTEyIDUuODEzYTIgMiAwIDAgMS0xLjI3NSAxLjI3NUwzIDEybDUuODEzIDEuOTEyYTIgMiAwIDAgMSAxLjI3NSAxLjI3NUwxMiAyMWwxLjkxMi01LjgxM2EyIDIgMCAwIDEgMS4yNzUtMS4yNzVMMjEgMTJsLTUuODEzLTEuOTEyYTIgMiAwIDAgMS0xLjI3NS0xLjI3NUwxMiAzWiIvPjwvc3ZnPg==" alt="AuroraVision" />
</p>

<h1 align="center">AuroraVision</h1>
<h3 align="center">Aurora Engine -- Multi-Agent E-commerce Visual AI Platform</h3>

<p align="center">
  Upload product images -> Multi-agent collaboration -> AI generates e-commerce hero images, detail pages & short videos<br/>
  <b>Director -> Asset -> Critic closed-loop / Aesthetic Self-Evolution / Tool Self-Discovery</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-14-black?logo=next.js" alt="Next.js" />
  <img src="https://img.shields.io/badge/FastAPI-0.109-009688?logo=fastapi" alt="FastAPI" />
  <img src="https://img.shields.io/badge/TypeScript-5.3-3178c6?logo=typescript" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-3.4-38bdf8?logo=tailwindcss" alt="Tailwind" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ed?logo=docker" alt="Docker" />
  <img src="https://img.shields.io/badge/Qwen-VL_&_Max-ff6a00" alt="Qwen" />
  <img src="https://img.shields.io/badge/Volcengine-Ark_API-blue" alt="Volcengine" />
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT" />
</p>

---

## Table of Contents

- [Overview](#overview)
- [Aurora Engine Architecture](#aurora-engine-architecture)
- [Multi-Agent System](#multi-agent-system)
- [Core Features](#core-features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Deployment](#deployment)
- [AI Model Usage](#ai-model-usage)
- [Core Pipeline](#core-pipeline)
- [Configuration](#configuration)
- [Roadmap](#roadmap)
- [License](#license)

---

## Overview

AuroraVision is a **multi-agent AI visual content generation platform** for e-commerce sellers. Unlike traditional linear generation pipelines, AuroraVision uses a **Director -> Asset -> Critic closed-loop architecture** where multiple AI agents collaborate, auto-review, adjust, and evolve to continuously improve generation quality.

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
|  - 6 hero images (5 styles x 9 platform adaptations)   |
|  - Detail page modules (hero + selling points + specs)  |
|  - 10s product video (cinematic/presenter/lifestyle)    |
+-------------------------------------------------------+
```

---

## Aurora Engine Architecture

```
                                +---------------+
                                |    Browser    |
                                |  (Next.js)    |
                                +-------+-------+
                                        | HTTP / WebSocket
                                        v
+----------------------------------------------------------+
|                      Nginx :80                            |
|  /api/* -> Backend    /ws/* -> Backend    /* -> Frontend   |
+----------+-----------------------+---------------+--------+
           |                       |               |
           v                       v               v
   +----------------+  +---------------+  +-----------+
   |  FastAPI :8000  |  |  FastAPI WS   |  | Next.js   |
   |  REST API       |  |  Realtime     |  |  :3000    |
   +--------+--------+  +-------+-------+  +-----------+
            |                    |
            v                    v
   +----------------------------------------------+
   |         Aurora Engine (Multi-Agent)           |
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
   |  - PromptEngine (style/platform/category)    |
   |  - QualityCritic (pixel + VL scoring)        |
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

## Multi-Agent System

### Director Agent

- **Model**: Qwen-VL-Max + Qwen-Max
- **Role**: Product analysis, generation strategy planning, failure adjustment
- **Self-Evolution**: Incorporates Memory Agent's historical experience into strategy

### Asset Agent

- **Model**: Volcengine Ark (doubao-seedream-4-0) + Jimeng Ti2V
- **Role**: Image/video/detail page generation execution
- **Pipeline**: Image-to-image, video generation, white-bg compositing

### Critic Agent

- **Model**: Qwen-VL-Max
- **Role**: Per-image quality check + batch diversity + overall aesthetic review
- **Scoring**: Pixel-level (40%) + VL semantic (60%) dual scoring

### Memory Agent

- **Storage**: SQLite `generation_records` table
- **Role**: Records prompt+score -> recalls high-scoring experiences -> self-evolution
- **Recall**: Same category+style high-score prompt keywords injected into Director

### Tool Registry

- **7 tool categories**: analyze / generate / evaluate / optimize / search
- **Auto-discovery**: Selects optimal tool combination by task type + budget + category
- **Search enhancement**: Qwen-Max e-commerce trend analysis (zero extra API cost)

### Closed-Loop Flow

```
Round 1:
  Director.plan()           --> Product analysis + strategy
  Asset.generate_images()   --> Generate 6 images (with PromptEngine refinement)
  Critic.evaluate()         --> Batch review + aesthetic scoring

  if score >= threshold --> Memory.record() --> Done
  if score < threshold  --> Round 2

Round 2:
  Director.adjust()         --> Improve low-scoring schemes based on Critic feedback
  Asset.generate_images()   --> Regenerate
  Memory.record()           --> Record experience --> Done
```

---

## Core Features

### Hero Image Generation

6 style variants with **PromptEngine** precise mapping:

| Style | Use Case | PromptEngine Mapping |
|-------|----------|---------------------|
| Minimal White | General / 3C / Home | Pure white bg, soft even lighting, 80% product fill |
| Lifestyle Scene | Food / Home / Baby | Natural environment, warm daylight, 60/40 product-scene |
| Luxury Feel | Beauty / Jewelry | Marble/silk, dramatic side lighting, black-gold palette |
| Gradient | Digital / Toys | Smooth gradient bg, uniform illumination, floating product |
| Fresh Natural | Food / Baby / Care | Green plants/wood, bright airy light, sage green palette |

**9 platforms**: Taobao, Tmall, JD, Pinduoduo, Douyin, Xiaohongshu, Kuaishou, 1688, Amazon

**6 category specializations**: Beauty, Digital, Food, Fashion, Home, Jewelry

### Detail Page Generation

AI auto-plans and generates: Hero banner -> Selling point modules -> Specs table -> Scene modules

### Product Video

3 video styles with Qwen-Max dynamic prompt generation:

| Style | Description | Structure |
|-------|------------|-----------|
| Product Showcase | Pure visual impact | Wide->Close->Wide 3-act |
| Presenter | Host-style demo | Intro->Demo->Recommend |
| Lifestyle | Scene-based | Hook->Showcase->Hero shot |

### Image Editor

Fabric.js-based online editor: drag, text editing, shapes, watermarks, HD export

### User System & Credits

Phone registration -> 50000 credits on signup -> 15 credits per generation -> Full transaction history

---

## Tech Stack

### Frontend
| Tech | Purpose |
|------|---------|
| Next.js 14 | App Router + SSR |
| TypeScript 5.3 | Type safety |
| Tailwind CSS 3.4 | Atomic CSS, Aurora gradient theme |
| Zustand | Lightweight state management |
| Fabric.js | Canvas image editor |

### Backend
| Tech | Purpose |
|------|---------|
| FastAPI 0.109 | Async web framework |
| SQLAlchemy 2.0 | ORM + async support |
| DashScope SDK | Qwen-VL / Qwen-Max AI calls |
| Volcengine Ark API v3 | doubao-seedream-4-0 image-to-image |
| Jimeng Ti2V API | Product video generation |
| Pillow + NumPy | Image processing + quality analysis |
| rembg | AI background removal |

### Multi-Agent Framework (Pure Python, Zero Extra Dependencies)
| Module | Purpose |
|--------|---------|
| Director Agent | Qwen-VL planning + strategy adjustment |
| Asset Agent | Wraps Ark/Jimeng generation |
| Critic Agent | Pixel+VL dual quality check + batch aesthetic review |
| Memory Agent | Aesthetic self-evolution via generation history |
| Tool Registry | 7-category tool auto-discovery + cost estimation |
| PromptEngine | 5 styles x 9 platforms x 6 categories mapping |
| QualityCritic | Pixel(40%) + Qwen-VL(60%) dual scoring |

---

## Project Structure

```
AuroraVision/
|
+-- packages/                           # Frontend Monorepo
|   +-- shared/                         # Shared types/API/hooks/utils
|   +-- web/                            # Next.js Web app
|   |   +-- src/app/                    # App Router (9 routes)
|   |   +-- src/components/             # Header, ActiveTaskGuard, etc.
|   +-- miniprogram/                    # WeChat Mini Program
|
+-- backend/                            # FastAPI Backend
|   +-- app/
|   |   +-- agents/                     # Multi-Agent Framework (Aurora Engine)
|   |   |   +-- base.py                # AgentRole / AgentMessage / PipelineContext
|   |   |   +-- director.py            # Director Agent (Qwen-VL plan + adjust)
|   |   |   +-- asset.py               # Asset Agent (image/video/detail gen)
|   |   |   +-- critic.py              # Critic Agent (batch review + aesthetics)
|   |   |   +-- memory.py              # Memory Agent (self-evolution)
|   |   |   +-- tools.py               # ToolRegistry (auto-discovery + search)
|   |   |   +-- pipeline.py            # Director->Asset->Critic orchestration
|   |   |
|   |   +-- services/                  # Business Logic
|   |   |   +-- prompt_engine.py       # Style/platform/category prompt mapping
|   |   |   +-- quality_critic.py      # Pixel + VL dual quality scoring
|   |   |   +-- image_gen.py           # Hero image generation + quality retry
|   |   |   +-- video_gen.py           # Video generation + dynamic prompts
|   |   |   +-- volcengine_image.py    # Volcengine Ark API v3
|   |   |   +-- volcengine_video.py    # Jimeng Ti2V API
|   |   |   +-- compositor.py          # Image compositing
|   |   |
|   |   +-- ai/                        # AI Provider abstraction
|   |   +-- api/                       # API routes
|   |   +-- workers/                   # Task worker (Pipeline/Legacy dual mode)
|   |   +-- knowledge/                 # E-commerce methodology knowledge base
|   |   +-- models.py                  # User/Task/CreditLog/GenerationRecord
|   |   +-- config.py                  # Settings
|   |
|   +-- requirements.txt
|   +-- Dockerfile
|
+-- nginx/nginx.conf
+-- docker-compose.yml
+-- deploy.sh
```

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

## Deployment

### Prerequisites

| Requirement | Minimum |
|-------------|---------|
| Docker | 20.10+ |
| Docker Compose | v2.0+ |
| RAM | 4GB+ |
| Network | Access to DashScope + Volcengine APIs |

### API Keys

| API | Source | Purpose |
|-----|--------|---------|
| `QWEN_API_KEY` | [DashScope Console](https://dashscope.console.aliyun.com/) | Qwen-VL analysis + Qwen-Max text |
| `ARK_API_KEY` | [Volcengine Ark Console](https://console.volcengine.com/ark) | doubao-seedream-4-0 image generation |
| `VOLCENGINE_ACCESS_KEY_ID/SECRET` | [Volcengine IAM](https://console.volcengine.com/iam) | Jimeng Ti2V video (optional) |

### Deploy

```bash
cp .env.example .env
vim .env
# Required: QWEN_API_KEY, ARK_API_KEY, SECRET_KEY
# Optional: VOLCENGINE_ACCESS_KEY_ID/SECRET (for video)
bash deploy.sh
```

---

## AI Model Usage

| Model | API | Purpose | Agent |
|-------|-----|---------|-------|
| Qwen-VL-Max | DashScope | Product analysis, quality scoring, aesthetic review | Director + Critic |
| Qwen-Max | DashScope | Copywriting, strategy adjustment, trend analysis, video prompts | Director + Tools |
| doubao-seedream-4-0 | Volcengine Ark v3 | Image-to-image (hero images + detail pages) | Asset |
| Jimeng Ti2V v30 Pro | Volcengine CV API | Image-to-video generation | Asset |
| rembg (local) | -- | AI background removal | Asset |

---

## Core Pipeline

### Hero Image Generation (Agent Pipeline)

```
User uploads images + selects style/platform
         |
         v
+------------------------------------------+
|  Tool Discovery                           |
|  Select optimal tools by task+budget      |
+-------------------+----------------------+
                    |
                    v
+------------------------------------------+
|  Memory.recall                            |
|  Recall high-scoring prompts for          |
|  same category+style                      |
+-------------------+----------------------+
                    |
                    v
+------------------------------------------+
|  Director.plan (Qwen-VL)                  |
|  Product recognition + 6 schemes          |
|  + inject historical experience           |
+-------------------+----------------------+
                    |
                    v
+------------------------------------------+
|  Asset.generate (Ark image-to-image)      |
|  Image 1: White-bg composite (100% safe)  |
|  Images 2-6: PromptEngine refine          |
|    -> Ark generate -> QualityCritic check  |
|    -> Smart retry (up to 2x)              |
|  Each image -> WebSocket push to frontend  |
+-------------------+----------------------+
                    |
                    v
+------------------------------------------+
|  Critic.evaluate (Batch review)           |
|  Diversity check + Qwen-VL aesthetic      |
|  pass -> Memory.record -> Done            |
|  fail -> Director.adjust -> Regenerate    |
+------------------------------------------+
```

---

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `QWEN_API_KEY` | DashScope API Key | Yes |
| `ARK_API_KEY` | Volcengine Ark API Key | Yes |
| `SECRET_KEY` | JWT signing secret | Yes |
| `VOLCENGINE_ACCESS_KEY_ID` | Volcengine AK (video) | No |
| `VOLCENGINE_SECRET_ACCESS_KEY` | Volcengine SK (video) | No |

### Agent Pipeline Config

| Setting | Default | Description |
|---------|---------|-------------|
| `USE_AGENT_PIPELINE` | `True` | Enable Agent closed-loop (False = legacy linear mode) |
| `PIPELINE_MAX_ROUNDS` | `2` | Max closed-loop rounds |
| `MEMORY_MIN_SCORE` | `0.8` | Min score to record in memory |
| `CRITIC_QUALITY_THRESHOLD` | `0.65` | Quality check pass threshold |
| `CRITIC_HIGH_BAR_THRESHOLD` | `0.75` | Premium category threshold |
| `CRITIC_MAX_RETRY` | `2` | Max retries per image |
| `GENERATE_COST` | `15` | Credits per generation |

---

## Roadmap

```
v0.1  Done - Basic Features
        - Hero images + detail pages + video
        - Image editor, user system, Docker deployment

v0.2  Done - Aurora Engine (Current)
        Phase 1: PromptEngine + QualityCritic + Enhanced Dedup
        Phase 2: Multi-Agent Framework (Director->Asset->Critic)
        Phase 3: Aesthetic Self-Evolution (Memory) + Tool Self-Discovery
        - Volcengine Ark API image generation
        - Jimeng Ti2V video generation
        - Mobile browser adaptation
        - Task state preservation

v0.3  Next - Experience Upgrade
        - WebSocket real-time progress
        - Template marketplace
        - Batch generation + queue
        - Image super-resolution

v0.4  Planned - Mini Program + App
        - WeChat Mini Program (Taro)
        - WeChat Pay integration
        - React Native App

v1.0  Planned - Commercial
        - Paid subscriptions (Basic/Pro/Enterprise)
        - Open API platform
        - E-commerce platform direct publishing
```

---

## License

[MIT](LICENSE) (c) 2024 AuroraVision

---

<p align="center">
  <sub>Built with Multi-Agent AI</sub>
</p>
