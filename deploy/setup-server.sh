#!/bin/bash
# ============================================================
# 腾讯云轻量应用服务器 2核2G 一键初始化脚本
# 运行方式: bash deploy/setup-server.sh
# ============================================================

set -e
echo "=========================================="
echo "  智能健身指导系统 - 服务器初始化"
echo "=========================================="

# -------- 1. 创建 2G Swap（2G 内存必须加 Swap 兜底）--------
echo ""
echo "[1/5] 创建 Swap 分区..."
if [ ! -f /swapfile ]; then
    fallocate -l 2G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
    echo "vm.swappiness=10" >> /etc/sysctl.conf
    sysctl -p
    echo "  Swap 创建完成 (2GB)"
else
    echo "  Swap 已存在，跳过"
fi

# -------- 2. 安装 Docker (如果未预装) --------
echo ""
echo "[2/5] 检查 Docker..."
if ! command -v docker &> /dev/null; then
    echo "  安装 Docker..."
    curl -fsSL https://get.docker.com | sh
    systemctl enable docker
    systemctl start docker
    echo "  Docker 安装完成"
else
    echo "  Docker 已安装: $(docker --version)"
fi

# -------- 3. 安装 Docker Compose (如果未预装) --------
echo ""
echo "[3/5] 检查 Docker Compose..."
if ! docker compose version &> /dev/null; then
    echo "  安装 Docker Compose 插件..."
    apt-get update && apt-get install -y docker-compose-plugin
    echo "  Docker Compose 安装完成"
else
    echo "  Docker Compose 已安装: $(docker compose version)"
fi

# -------- 4. 配置防火墙 --------
echo ""
echo "[4/5] 配置防火墙..."
if command -v ufw &> /dev/null; then
    ufw allow 22/tcp     # SSH
    ufw allow 80/tcp     # 前端
    ufw allow 8000/tcp   # 后端 API（调试用，生产可关闭）
    ufw --force enable
    echo "  防火墙规则已配置"
else
    echo "  未检测到 ufw，请在腾讯云控制台配置安全组"
    echo "  需要开放端口: 22, 80, 8000"
fi

# -------- 5. 初始化项目 --------
echo ""
echo "[5/5] 初始化项目配置..."
PROJ_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJ_DIR"

if [ ! -f .env ]; then
    cp .env.example .env
    RANDOM_KEY=$(openssl rand -hex 32)
    sed -i "s/change-this-in-production-to-a-random-string/$RANDOM_KEY/" .env
    echo "  .env 已生成（SECRET_KEY 已自动随机化）"
    echo "  请编辑 .env 修改 MYSQL_ROOT_PASSWORD"
else
    echo "  .env 已存在，跳过"
fi

echo ""
echo "=========================================="
echo "  初始化完成！"
echo "=========================================="
echo ""
echo "  下一步："
echo "  1. 编辑 .env 修改数据库密码"
echo "     vi .env"
echo ""
echo "  2. 一键启动所有服务"
echo "     docker compose up -d --build"
echo ""
echo "  3. 查看运行状态"
echo "     docker compose ps"
echo ""
echo "  4. 访问系统"
echo "     前端: http://$(curl -s ifconfig.me 2>/dev/null || echo '你的服务器IP')"
echo "     API:  http://$(curl -s ifconfig.me 2>/dev/null || echo '你的服务器IP'):8000/docs"
echo ""
