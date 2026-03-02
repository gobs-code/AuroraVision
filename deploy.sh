#!/usr/bin/env bash
#
# AuroraVision 一键部署脚本
# 用法: bash deploy.sh
#
set -euo pipefail

# =================== 颜色输出 ===================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

info()  { echo -e "${CYAN}[INFO]${NC}  $*"; }
ok()    { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
fail()  { echo -e "${RED}[FAIL]${NC}  $*"; exit 1; }

# =================== 前置检查 ===================
info "检查运行环境..."

command -v docker >/dev/null 2>&1 || fail "未安装 Docker，请先安装: https://docs.docker.com/get-docker/"
command -v docker compose >/dev/null 2>&1 || command -v docker-compose >/dev/null 2>&1 || fail "未安装 Docker Compose"

COMPOSE_CMD="docker compose"
if ! docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD="docker-compose"
fi

ok "Docker 环境就绪"

# =================== 进入项目目录 ===================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
info "项目目录: $SCRIPT_DIR"

# =================== 环境配置 ===================
if [ ! -f .env ]; then
  if [ -f .env.example ]; then
    cp .env.example .env
    warn ".env 文件不存在，已从 .env.example 创建"
    warn "请编辑 .env 文件填入你的 QWEN_API_KEY"
    echo ""
    echo "  vi .env"
    echo ""
    read -p "已编辑好 .env？按回车继续，Ctrl+C 退出..." _
  else
    fail "找不到 .env 和 .env.example，请先配置环境变量"
  fi
fi

# 验证关键环境变量
source .env
if [ -z "${QWEN_API_KEY:-}" ] || [ "$QWEN_API_KEY" = "sk-xxxxx" ]; then
  warn "QWEN_API_KEY 未设置或为默认值，AI 生成功能将不可用"
  read -p "是否继续部署？(y/N) " -n 1 -r
  echo
  [[ $REPLY =~ ^[Yy]$ ]] || exit 0
fi

ok "环境变量已加载"

# =================== 构建镜像 ===================
echo ""
info "=============================="
info "  开始构建 Docker 镜像..."
info "=============================="
echo ""

$COMPOSE_CMD build --parallel 2>&1 | while IFS= read -r line; do
  echo "  $line"
done

ok "镜像构建完成"

# =================== 停止旧容器 ===================
info "停止旧容器（如果有）..."
$COMPOSE_CMD down --remove-orphans 2>/dev/null || true

# =================== 启动服务 ===================
echo ""
info "=============================="
info "  启动所有服务..."
info "=============================="
echo ""

$COMPOSE_CMD up -d

# =================== 等待服务就绪 ===================
info "等待服务启动..."
MAX_WAIT=60
WAITED=0

while [ $WAITED -lt $MAX_WAIT ]; do
  if curl -sf http://localhost/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 2
  WAITED=$((WAITED + 2))
  printf "."
done
echo ""

if [ $WAITED -ge $MAX_WAIT ]; then
  warn "服务启动超时，请检查日志:"
  echo "  $COMPOSE_CMD logs"
else
  ok "所有服务已就绪！"
fi

# =================== 显示状态 ===================
echo ""
echo "==========================================="
echo ""
$COMPOSE_CMD ps
echo ""
echo "==========================================="
echo ""
echo -e "  ${GREEN}AuroraVision 部署成功！${NC}"
echo ""

# 获取服务器 IP
SITE_URL="${SITE_URL:-http://localhost}"
echo -e "  访问地址:  ${CYAN}${SITE_URL}${NC}"
echo ""
echo "  常用命令:"
echo "    查看日志:   $COMPOSE_CMD logs -f"
echo "    重启服务:   $COMPOSE_CMD restart"
echo "    停止服务:   $COMPOSE_CMD down"
echo "    更新部署:   git pull && bash deploy.sh"
echo ""
echo "==========================================="
