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
set -euo pipefail

# =================== 配置 ===================
# GitHub Token（用于免密拉取代码）
# 修改方式: 替换下面的 GITHUB_TOKEN 值，或设置环境变量 GITHUB_TOKEN
GITHUB_TOKEN="${GITHUB_TOKEN:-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}"
GITHUB_USER="gobs-code"
GITHUB_REPO="AuroraVision"
REPO_URL="https://${GITHUB_USER}:${GITHUB_TOKEN}@github.com/${GITHUB_USER}/${GITHUB_REPO}.git"
INSTALL_DIR="/opt/auroravision"
SKIP_PULL=false

# 解析参数
for arg in "$@"; do
  case $arg in
    --skip-pull) SKIP_PULL=true ;;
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

# =================== 1. 前置检查 ===================
step "① 环境检查"

command -v git >/dev/null 2>&1    || fail "未安装 Git"
command -v docker >/dev/null 2>&1 || fail "未安装 Docker，请先安装: https://docs.docker.com/get-docker/"

COMPOSE_CMD="docker compose"
if ! docker compose version >/dev/null 2>&1; then
  if command -v docker-compose >/dev/null 2>&1; then
    COMPOSE_CMD="docker-compose"
  else
    fail "未安装 Docker Compose"
  fi
fi

ok "Git:            $(git --version | cut -d' ' -f3)"
ok "Docker:         $(docker --version | cut -d' ' -f3 | tr -d ',')"
ok "Docker Compose: $($COMPOSE_CMD version --short 2>/dev/null || echo '已就绪')"

# =================== 2. 拉取代码 ===================
step "② 拉取代码"

# 判断当前是否在项目目录内
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -f "$SCRIPT_DIR/docker-compose.yml" ] && [ -d "$SCRIPT_DIR/backend" ]; then
  # 脚本在项目内运行
  PROJECT_DIR="$SCRIPT_DIR"
  cd "$PROJECT_DIR"

  if [ "$SKIP_PULL" = true ]; then
    info "跳过代码拉取（--skip-pull）"
  else
    info "检测到已有项目，拉取最新代码..."
    CURRENT_HASH=$(git rev-parse HEAD 2>/dev/null || echo "unknown")

    git pull origin main 2>&1 || {
      warn "git pull 失败，尝试强制同步..."
      git fetch origin main
      git reset --hard origin/main
    }

    NEW_HASH=$(git rev-parse HEAD 2>/dev/null || echo "unknown")
    if [ "$CURRENT_HASH" = "$NEW_HASH" ]; then
      ok "代码已是最新 ($NEW_HASH)"
    else
      ok "代码已更新: ${CURRENT_HASH:0:7} → ${NEW_HASH:0:7}"
    fi
  fi
else
  # 首次部署，克隆项目
  if [ -d "$INSTALL_DIR" ] && [ -f "$INSTALL_DIR/docker-compose.yml" ]; then
    info "检测到 $INSTALL_DIR 已存在，拉取最新代码..."
    PROJECT_DIR="$INSTALL_DIR"
    cd "$PROJECT_DIR"
    git pull origin main 2>&1 || {
      warn "git pull 失败，尝试强制同步..."
      git fetch origin main
      git reset --hard origin/main
    }
    ok "代码已更新"
  else
    info "首次部署，克隆项目到 $INSTALL_DIR ..."
    git clone "$REPO_URL" "$INSTALL_DIR" 2>&1
    PROJECT_DIR="$INSTALL_DIR"
    cd "$PROJECT_DIR"
    ok "代码克隆完成"
  fi
fi

info "项目目录: $PROJECT_DIR"
info "当前版本: $(git log --oneline -1)"

# =================== 3. 环境配置 ===================
step "③ 环境配置"

if [ ! -f .env ]; then
  if [ -f .env.example ]; then
    cp .env.example .env
    warn ".env 文件不存在，已从 .env.example 创建"
    echo ""
    echo -e "  ${YELLOW}请编辑 .env 文件填入必要配置：${NC}"
    echo ""
    echo "    QWEN_API_KEY=sk-你的通义千问API密钥"
    echo "    SECRET_KEY=一个随机字符串"
    echo "    SITE_URL=http://你的服务器IP"
    echo ""
    echo "  编辑命令:  vi $PROJECT_DIR/.env"
    echo ""
    read -p "  编辑好后按回车继续，Ctrl+C 退出..." _
  else
    fail "找不到 .env 和 .env.example"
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
  # 自动生成一个随机密钥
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
$COMPOSE_CMD build --parallel 2>&1 | while IFS= read -r line; do
  echo "  $line"
done
BUILD_END=$(date +%s)

ok "镜像构建完成（耗时 $((BUILD_END - BUILD_START)) 秒）"

# =================== 5. 启动服务 ===================
step "⑤ 启动服务"

info "停止旧容器..."
$COMPOSE_CMD down --remove-orphans 2>/dev/null || true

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
