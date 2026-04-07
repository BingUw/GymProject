#!/bin/bash
# ============================================================
# AutoDL 一键环境安装脚本
# 运行方式: bash deploy/autodl/setup.sh
# 只需运行一次，安装所有依赖
# ============================================================

set -e
PROJ_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
DATA_DIR="/root/autodl-tmp/gym-data"

echo "=========================================="
echo "  智能健身指导系统 - AutoDL 环境安装"
echo "=========================================="
echo "  项目目录: $PROJ_DIR"
echo "  数据目录: $DATA_DIR"
echo ""

# -------- 1. 安装系统依赖 --------
echo "[1/6] 安装系统依赖..."
apt-get update -qq
apt-get install -y -qq mysql-server redis-server nginx > /dev/null 2>&1

# 安装 Node.js 18+ (前端构建工具链需要)
REQUIRED_NODE_MAJOR=18
CURRENT_NODE_MAJOR=$(node -v 2>/dev/null | sed 's/v\([0-9]*\).*/\1/' || echo "0")
if [ "$CURRENT_NODE_MAJOR" -lt "$REQUIRED_NODE_MAJOR" ]; then
    echo "  系统 Node.js 版本过低 ($(node -v 2>/dev/null || echo '未安装'))，安装 Node.js 18..."
    curl -fsSL https://nodejs.org/dist/v18.20.8/node-v18.20.8-linux-x64.tar.xz -o /tmp/node18.tar.xz
    tar -xJf /tmp/node18.tar.xz -C /usr/local --strip-components=1
    rm -f /tmp/node18.tar.xz
    hash -r
fi
echo "  完成 (Node $(node -v), npm v$(npm -v))"

# -------- 2. 配置 MySQL --------
echo "[2/6] 配置 MySQL..."
service mysql start

# 等 MySQL 就绪
for i in {1..10}; do
    if mysqladmin ping -h localhost --silent 2>/dev/null; then
        break
    fi
    sleep 1
done

mysql -u root <<EOF
ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY 'gym_fitness_2026';
CREATE DATABASE IF NOT EXISTS gym_fitness CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
FLUSH PRIVILEGES;
EOF

# 导入表结构
mysql -u root -pgym_fitness_2026 gym_fitness < "$PROJ_DIR/deploy/mysql/init.sql" 2>/dev/null || true

# 写入低内存 MySQL 配置
cat > /etc/mysql/mysql.conf.d/gym_custom.cnf <<CNFEOF
[mysqld]
innodb_buffer_pool_size = 128M
innodb_log_buffer_size = 8M
key_buffer_size = 16M
max_connections = 30
performance_schema = OFF
CNFEOF

service mysql restart
echo "  MySQL 已配置并启动"

# -------- 3. 配置 Redis --------
echo "[3/6] 配置 Redis..."
sed -i 's/^# maxmemory .*/maxmemory 64mb/' /etc/redis/redis.conf
sed -i 's/^# maxmemory-policy .*/maxmemory-policy allkeys-lru/' /etc/redis/redis.conf
service redis-server start
echo "  Redis 已启动"

# -------- 4. 安装后端 Python 依赖 --------
echo "[4/6] 安装后端 Python 依赖..."
cd "$PROJ_DIR/backend"
pip install -q -r requirements.txt
echo "  后端依赖安装完成"

# -------- 5. 构建前端 --------
echo "[5/6] 构建前端..."
cd "$PROJ_DIR/frontend"
npm install --silent 2>/dev/null
npm run build 2>/dev/null
echo "  前端构建完成"

# -------- 6. 配置 Nginx --------
echo "[6/6] 配置 Nginx..."
sed -i 's/^user www-data;/user root;/' /etc/nginx/nginx.conf
cp "$PROJ_DIR/deploy/autodl/nginx.conf" /etc/nginx/sites-available/gym
ln -sf /etc/nginx/sites-available/gym /etc/nginx/sites-enabled/gym
rm -f /etc/nginx/sites-enabled/default
nginx -t && service nginx restart
echo "  Nginx 已配置并启动"

# -------- 创建数据目录 --------
mkdir -p "$DATA_DIR/uploads"
mkdir -p "$DATA_DIR/checkpoints"

# -------- 写入后端环境文件 --------
if [ ! -f "$PROJ_DIR/backend/.env" ]; then
    SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
    cat > "$PROJ_DIR/backend/.env" <<ENVEOF
DATABASE_URL=mysql+asyncmy://root:gym_fitness_2026@localhost:3306/gym_fitness
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=$SECRET_KEY
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
UPLOAD_DIR=$DATA_DIR/uploads
ENVEOF
    echo ""
    echo "  .env 已生成（SECRET_KEY 已自动随机化）"
fi

echo ""
echo "=========================================="
echo "  环境安装完成！"
echo "=========================================="
echo ""
echo "  启动所有服务:"
echo "    bash deploy/autodl/start.sh"
echo ""
echo "  停止所有服务:"
echo "    bash deploy/autodl/stop.sh"
echo ""
echo "  访问地址: 在 AutoDL 控制台点击「自定义服务」"
echo ""
