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
# 内部标记：代码已更新后重新执行自身时带上此参数，避免无限循环
_ALREADY_UPDATED=false

# 解析参数
for arg in "$@"; do
  case $arg in
    --skip-pull) SKIP_PULL=true ;;
    --reset-db) RESET_DB=true ;;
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
echo -e "${BOLD}    ✦ AuroraVision 一键部署${NC}"
echo -e "    电商视觉内容 AI 生成平台"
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

BUILD_START=$(date +%s)
$COMPOSE_CMD build --no-cache --parallel 2>&1 | while IFS= read -r line; do
  echo "  $line"
done
BUILD_END=$(date +%s)

ok "镜像构建完成（耗时 $((BUILD_END - BUILD_START)) 秒）"

# =================== 5. 启动服务 ===================
step "⑤ 启动服务"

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

# =================== 6. 健康检查 ===================
step "⑥ 健康检查"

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

# =================== 7. 完成 ===================
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                                              ║${NC}"
echo -e "${GREEN}║     ✦ AuroraVision 部署完成！                ║${NC}"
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
echo "    查看日志      $COMPOSE_CMD logs -f"
echo "    查看后端日志  $COMPOSE_CMD logs -f backend"
echo "    重启服务      $COMPOSE_CMD restart"
echo "    停止服务      $COMPOSE_CMD down"
echo "    更新部署      bash deploy.sh"
echo ""
