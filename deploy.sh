#!/usr/bin/env bash
#
# AuroraVision 一键部署脚本
#
# 首次部署:
#   bash deploy.sh
#
# 更新部署（自动拉取最新代码）:
#   bash deploy.sh
#
# 仅更新后端:
#   bash deploy.sh --backend
#
# 跳过拉取，直接构建部署:
#   bash deploy.sh --skip-pull
#
# 重置数据库（清除所有用户数据重新开始）:
#   bash deploy.sh --reset-db
#
set -euo pipefail

# =================== 配置 ===================
GITHUB_TOKEN="${GITHUB_TOKEN:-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}"
GITHUB_USER="gobs-code"
GITHUB_REPO="AuroraVision"
REPO_URL="https://${GITHUB_USER}:${GITHUB_TOKEN}@github.com/${GITHUB_USER}/${GITHUB_REPO}.git"
INSTALL_DIR="/AuroraVision"
SKIP_PULL=false
RESET_DB=false
BACKEND_ONLY=false
# 内部标记：代码已更新后重新执行自身时带上此参数，避免无限循环
_ALREADY_UPDATED=false

# 解析参数
for arg in "$@"; do
  case $arg in
    --skip-pull) SKIP_PULL=true ;;
    --reset-db) RESET_DB=true ;;
    --backend) BACKEND_ONLY=true ;;
    --_already-updated) _ALREADY_UPDATED=true ;;
  esac
done

# =================== 颜色输出 ===================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

info()  { echo -e "${CYAN}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[ OK ]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
fail()  { echo -e "${RED}[FAIL]${NC}  $*"; exit 1; }
step()  { echo -e "\n${BOLD}━━━ $* ━━━${NC}\n"; }

echo ""
echo -e "${BOLD}    ✦ AuroraVision v0.2 一键部署${NC}"
echo -e "    电商视觉内容 AI 生成平台 · Aurora Engine 多智能体系统"
echo ""

# =================== 1. 拉取最新代码（最先执行） ===================
step "① 拉取代码"

if [ "$SKIP_PULL" = true ]; then
  info "跳过代码拉取（--skip-pull）"
elif [ "$_ALREADY_UPDATED" = true ]; then
  info "代码已是最新（自动重载）"
else
  # 判断当前是否在项目目录内
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

  if [ -f "$SCRIPT_DIR/docker-compose.yml" ] && [ -d "$SCRIPT_DIR/backend" ]; then
    # 脚本在项目目录内运行
    cd "$SCRIPT_DIR"
    info "检测到项目目录，拉取最新代码..."
    CURRENT_HASH=$(git rev-parse HEAD 2>/dev/null || echo "unknown")

    git pull origin main 2>&1 || {
      warn "git pull 失败，尝试强制同步..."
      git fetch origin main
      git reset --hard origin/main
    }

    NEW_HASH=$(git rev-parse HEAD 2>/dev/null || echo "unknown")
    if [ "$CURRENT_HASH" != "$NEW_HASH" ]; then
      ok "代码已更新: ${CURRENT_HASH:0:7} → ${NEW_HASH:0:7}"
      info "重新加载最新部署脚本..."
      exec bash "$SCRIPT_DIR/deploy.sh" --_already-updated "$@"
    fi
    ok "代码已是最新 (${CURRENT_HASH:0:7})"

  elif [ -d "$INSTALL_DIR" ] && [ -f "$INSTALL_DIR/docker-compose.yml" ]; then
    # 已有安装目录
    cd "$INSTALL_DIR"
    info "拉取最新代码到 $INSTALL_DIR ..."
    CURRENT_HASH=$(git rev-parse HEAD 2>/dev/null || echo "unknown")

    git pull origin main 2>&1 || {
      warn "git pull 失败，尝试强制同步..."
      git fetch origin main
      git reset --hard origin/main
    }

    NEW_HASH=$(git rev-parse HEAD 2>/dev/null || echo "unknown")
    if [ "$CURRENT_HASH" != "$NEW_HASH" ]; then
      ok "代码已更新: ${CURRENT_HASH:0:7} → ${NEW_HASH:0:7}"
      info "重新加载最新部署脚本..."
      exec bash "$INSTALL_DIR/deploy.sh" --_already-updated
    fi
    ok "代码已是最新 (${CURRENT_HASH:0:7})"

  else
    # 首次部署，克隆项目（此时只需要 git）
    if ! command -v git >/dev/null 2>&1; then
      info "未检测到 Git，正在自动安装..."
      if command -v apt-get >/dev/null 2>&1; then
        sudo apt-get update -qq && sudo apt-get install -y -qq git
      elif command -v yum >/dev/null 2>&1; then
        sudo yum install -y -q git
      elif command -v dnf >/dev/null 2>&1; then
        sudo dnf install -y -q git
      elif command -v pacman >/dev/null 2>&1; then
        sudo pacman -Sy --noconfirm git
      else
        fail "无法自动安装 Git，请手动安装后重试"
      fi
      ok "Git 安装完成"
    fi

    info "首次部署，克隆项目到 $INSTALL_DIR ..."
    git clone "$REPO_URL" "$INSTALL_DIR" 2>&1
    ok "代码克隆完成"
    info "使用最新部署脚本重新执行..."
    exec bash "$INSTALL_DIR/deploy.sh" --_already-updated
  fi
fi

# 确定项目目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/docker-compose.yml" ]; then
  PROJECT_DIR="$SCRIPT_DIR"
else
  PROJECT_DIR="$INSTALL_DIR"
fi
cd "$PROJECT_DIR"

info "项目目录: $PROJECT_DIR"
info "当前版本: $(git log --oneline -1)"

# =================== 2. 环境检查 & 自动安装 ===================
step "② 环境检查"

# ---------- Git ----------
if ! command -v git >/dev/null 2>&1; then
  info "未检测到 Git，正在自动安装..."
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update -qq && sudo apt-get install -y -qq git
  elif command -v yum >/dev/null 2>&1; then
    sudo yum install -y -q git
  elif command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y -q git
  elif command -v pacman >/dev/null 2>&1; then
    sudo pacman -Sy --noconfirm git
  else
    fail "无法自动安装 Git，请手动安装后重试"
  fi
  ok "Git 安装完成"
fi

# ---------- Docker ----------
if ! command -v docker >/dev/null 2>&1; then
  info "未检测到 Docker，正在自动安装..."
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL https://get.docker.com | sudo sh
  elif command -v wget >/dev/null 2>&1; then
    wget -qO- https://get.docker.com | sudo sh
  else
    fail "需要 curl 或 wget 来安装 Docker，请先安装其中之一"
  fi

  # 启动 Docker 服务
  sudo systemctl enable docker 2>/dev/null || true
  sudo systemctl start docker 2>/dev/null || true

  # 将当前用户加入 docker 组（避免需要 sudo）
  sudo usermod -aG docker "$USER" 2>/dev/null || true

  ok "Docker 安装完成"
fi

# ---------- Docker 国内镜像加速 ----------
DOCKER_DAEMON_JSON="/etc/docker/daemon.json"
if [ ! -f "$DOCKER_DAEMON_JSON" ] || ! grep -q "registry-mirrors" "$DOCKER_DAEMON_JSON" 2>/dev/null; then
  info "配置 Docker 国内镜像加速..."
  sudo mkdir -p /etc/docker
  sudo tee "$DOCKER_DAEMON_JSON" > /dev/null <<'DAEMON_EOF'
{
  "registry-mirrors": [
    "https://registry.cn-hangzhou.aliyuncs.com",
    "https://mirror.ccs.tencentyun.com",
    "https://docker.m.daocloud.io"
  ]
}
DAEMON_EOF
  sudo systemctl daemon-reload 2>/dev/null || true
  sudo systemctl restart docker 2>/dev/null || true
  ok "Docker 镜像加速已配置"
fi

# ---------- Docker Compose ----------
COMPOSE_CMD="docker compose"
if ! docker compose version >/dev/null 2>&1; then
  if command -v docker-compose >/dev/null 2>&1; then
    COMPOSE_CMD="docker-compose"
  else
    info "未检测到 Docker Compose，正在自动安装..."
    COMPOSE_VERSION="v2.24.5"
    ARCH=$(uname -m)
    case "$ARCH" in
      x86_64)  ARCH="x86_64" ;;
      aarch64) ARCH="aarch64" ;;
      armv7l)  ARCH="armv7" ;;
      *) fail "不支持的架构: $ARCH" ;;
    esac
    sudo mkdir -p /usr/local/lib/docker/cli-plugins
    sudo curl -fsSL "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-linux-${ARCH}" \
      -o /usr/local/lib/docker/cli-plugins/docker-compose
    sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
    ok "Docker Compose 安装完成"
  fi
fi

ok "Git:            $(git --version | cut -d' ' -f3)"
ok "Docker:         $(docker --version | cut -d' ' -f3 | tr -d ',')"
ok "Docker Compose: $($COMPOSE_CMD version --short 2>/dev/null || echo '已就绪')"

# =================== 3. 环境配置 ===================
step "③ 环境配置"

if [ ! -f .env ]; then
  # 首次部署，从 .env.example 复制
  if [ -f .env.example ]; then
    cp .env.example .env
    ok ".env 已从 .env.example 自动生成"
  else
    fail "找不到 .env 和 .env.example"
  fi
else
  # .env 已存在，检查关键配置是否还是默认值，如果是则用 .env.example 覆盖
  if grep -q "QWEN_API_KEY=sk-xxxxx" .env 2>/dev/null; then
    info ".env 中 QWEN_API_KEY 为默认值，从 .env.example 更新..."
    cp .env.example .env
    ok ".env 已更新"
  fi
fi

# 验证关键环境变量
set -a
source .env
set +a

ENV_OK=true
if [ -z "${QWEN_API_KEY:-}" ] || [ "${QWEN_API_KEY}" = "sk-xxxxx" ]; then
  warn "QWEN_API_KEY 未设置，AI 生成功能将不可用"
  ENV_OK=false
fi
if [ -z "${SECRET_KEY:-}" ] || [ "${SECRET_KEY}" = "your-random-secret-key-here" ]; then
  NEW_KEY=$(head -c 32 /dev/urandom | base64 | tr -d '/+=' | head -c 32)
  sed -i "s|SECRET_KEY=.*|SECRET_KEY=${NEW_KEY}|" .env
  info "已自动生成 SECRET_KEY"
fi

if [ "$ENV_OK" = false ]; then
  read -p "  是否继续部署？(y/N) " -n 1 -r
  echo
  [[ $REPLY =~ ^[Yy]$ ]] || exit 0
fi

ok "环境变量已加载"

# =================== 4. 构建镜像 ===================
step "④ 构建 Docker 镜像"

info "Docker 镜像内置依赖清单:"
echo "  系统层:  libgl1, libglib2.0-0, ffmpeg, fonts-noto-cjk"
echo "  Python:  FastAPI, SQLAlchemy, Pillow, rembg, dashscope, google-genai, yt-dlp, httpx"
echo "  AI模型:  rembg/u2net (预下载), 阿里巴巴普惠体字体"

BUILD_START=$(date +%s)
if [ "$BACKEND_ONLY" = true ]; then
  info "仅构建后端镜像（--backend）..."
  $COMPOSE_CMD build --no-cache backend 2>&1 | while IFS= read -r line; do
    echo "  $line"
  done
else
  $COMPOSE_CMD build --no-cache --parallel 2>&1 | while IFS= read -r line; do
    echo "  $line"
  done
fi
BUILD_END=$(date +%s)

ok "镜像构建完成（耗时 $((BUILD_END - BUILD_START)) 秒）"

# =================== 5. 启动服务 ===================
step "⑤ 启动服务"

if [ "$BACKEND_ONLY" = true ]; then
  info "仅重启后端..."
  $COMPOSE_CMD up -d --force-recreate backend
else
  info "停止旧容器..."
  $COMPOSE_CMD down --remove-orphans 2>/dev/null || true

  # 重置数据库（如果指定了 --reset-db）
  if [ "$RESET_DB" = true ]; then
    warn "正在重置数据库..."
    docker volume rm auroravision_backend_uploads auroravision_backend_generated 2>/dev/null || true
    ok "数据库已重置，所有用户数据已清除"
  fi

  info "启动所有服务..."
  $COMPOSE_CMD up -d
fi

# =================== 5.5 数据库自动迁移 ===================
step "⑤.5 数据库迁移"

info "等待后端启动..."
sleep 3

# 获取后端容器名
BACKEND_CONTAINER=$($COMPOSE_CMD ps -q backend 2>/dev/null || echo "")
if [ -n "$BACKEND_CONTAINER" ]; then
  info "检查数据库表结构..."

  # 自动添加缺失的列（幂等，已存在则跳过）
  MIGRATIONS=(
    "ALTER TABLE tasks ADD COLUMN task_type VARCHAR(20) DEFAULT 'generate'"
    "ALTER TABLE tasks ADD COLUMN progress INTEGER DEFAULT 0"
    "ALTER TABLE tasks ADD COLUMN scene_type VARCHAR(30) DEFAULT 'main_image'"
    "ALTER TABLE tasks ADD COLUMN extra_config TEXT DEFAULT '{}'"
  )

  for sql in "${MIGRATIONS[@]}"; do
    COL_NAME=$(echo "$sql" | grep -oP 'ADD COLUMN \K\w+')
    docker exec "$BACKEND_CONTAINER" python -c "
import sqlite3
conn = sqlite3.connect('./data/auroravision.db')
cursor = conn.cursor()
try:
    cursor.execute(\"$sql\")
    conn.commit()
    print(f'  + 添加列: $COL_NAME')
except Exception as e:
    if 'duplicate column' in str(e).lower():
        print(f'  = 列已存在: $COL_NAME')
    else:
        print(f'  ! 迁移失败: {e}')
conn.close()
" 2>/dev/null || warn "迁移命令执行失败: $COL_NAME"
  done

  # ── 创建 generation_records 表（审美自进化记忆） ──
  info "检查 generation_records 表..."
  docker exec "$BACKEND_CONTAINER" python -c "
import sqlite3
conn = sqlite3.connect('./data/auroravision.db')
cursor = conn.cursor()
cursor.execute('''
CREATE TABLE IF NOT EXISTS generation_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id VARCHAR(50),
    user_id VARCHAR(50),
    category VARCHAR(50),
    style VARCHAR(50),
    platform VARCHAR(50),
    scheme_index INTEGER DEFAULT 0,
    prompt_used TEXT,
    score FLOAT DEFAULT 0.0,
    pixel_score FLOAT DEFAULT 0.0,
    vl_score FLOAT DEFAULT 0.0,
    retry_count INTEGER DEFAULT 0,
    generation_time_ms INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')
cursor.execute('CREATE INDEX IF NOT EXISTS idx_gen_records_score ON generation_records(score)')
cursor.execute('CREATE INDEX IF NOT EXISTS idx_gen_records_category ON generation_records(category, style)')
conn.commit()
print('  = generation_records 表已就绪')
conn.close()
" 2>/dev/null || warn "generation_records 表创建失败"

  ok "数据库迁移完成"
else
  warn "未找到后端容器，跳过数据库迁移"
fi

# =================== 6. 依赖验证 ===================
step "⑥ 依赖验证"

if [ -n "$BACKEND_CONTAINER" ]; then
  info "验证后端容器内关键依赖..."

  # 检查系统依赖
  docker exec "$BACKEND_CONTAINER" sh -c '
    echo "  系统依赖:"
    printf "    ffmpeg:     "; ffmpeg -version 2>&1 | head -1 | cut -d" " -f3 || echo "未安装!"
    printf "    ffprobe:    "; ffprobe -version 2>&1 | head -1 | cut -d" " -f3 || echo "未安装!"
    printf "    yt-dlp:     "; yt-dlp --version 2>/dev/null || echo "未安装!"
    echo ""
    echo "  Python 依赖:"
    printf "    FastAPI:    "; python -c "import fastapi; print(fastapi.__version__)" 2>/dev/null || echo "未安装!"
    printf "    Pillow:     "; python -c "import PIL; print(PIL.__version__)" 2>/dev/null || echo "未安装!"
    printf "    httpx:      "; python -c "import httpx; print(httpx.__version__)" 2>/dev/null || echo "未安装!"
    printf "    rembg:      "; python -c "import rembg; print(\"OK\")" 2>/dev/null || echo "未安装!"
    printf "    dashscope:  "; python -c "import dashscope; print(dashscope.__version__)" 2>/dev/null || echo "未安装!"
    printf "    google-genai:"; python -c "import google.genai; print(\" OK\")" 2>/dev/null || echo " 未安装!"
    printf "    yt-dlp(py): "; python -c "import yt_dlp; print(yt_dlp.version.__version__)" 2>/dev/null || echo "未安装!"
    echo ""
    echo "  Aurora Engine 智能体模块:"
    printf "    agents:     "; python -c "from app.agents import run_pipeline; print(\"OK\")" 2>/dev/null || echo "未加载!"
    printf "    prompt_eng: "; python -c "from app.services.prompt_engine import prompt_engine; print(\"OK\")" 2>/dev/null || echo "未加载!"
    printf "    critic:     "; python -c "from app.services.quality_critic import quality_critic; print(\"OK\")" 2>/dev/null || echo "未加载!"
  ' 2>/dev/null || warn "依赖验证失败"

  ok "依赖验证完成"
fi

# =================== 7. 健康检查 ===================
step "⑦ 健康检查"

MAX_WAIT=90
WAITED=0
HEALTH_OK=false

while [ $WAITED -lt $MAX_WAIT ]; do
  if curl -sf http://localhost/api/health >/dev/null 2>&1; then
    HEALTH_OK=true
    break
  fi
  sleep 2
  WAITED=$((WAITED + 2))
  printf "."
done
echo ""

if [ "$HEALTH_OK" = true ]; then
  ok "所有服务健康检查通过（${WAITED}s）"
else
  warn "健康检查超时（${MAX_WAIT}s），服务可能仍在启动中"
  warn "查看日志: $COMPOSE_CMD logs -f"
fi

# =================== 8. 完成 ===================
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                                              ║${NC}"
echo -e "${GREEN}║   ✦ AuroraVision v0.2 部署完成！             ║${NC}"
echo -e "${GREEN}║                                              ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════╝${NC}"
echo ""

# 服务状态
$COMPOSE_CMD ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null || $COMPOSE_CMD ps

SITE_URL="${SITE_URL:-http://localhost}"
echo ""
echo -e "  访问地址:  ${CYAN}${BOLD}${SITE_URL}${NC}"
echo ""
echo -e "  ${BOLD}常用命令:${NC}"
echo "    查看日志        sudo $COMPOSE_CMD logs -f"
echo "    查看后端日志    sudo $COMPOSE_CMD logs -f backend"
echo "    重启服务        sudo $COMPOSE_CMD restart"
echo "    停止服务        sudo $COMPOSE_CMD down"
echo "    更新全部        sudo bash deploy.sh"
echo "    仅更新后端      sudo bash deploy.sh --backend"
echo ""
