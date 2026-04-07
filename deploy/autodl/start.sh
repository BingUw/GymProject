#!/bin/bash
# ============================================================
# AutoDL 启动所有服务
# ============================================================

PROJ_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
LOG_DIR="/root/autodl-tmp/gym-data/logs"
mkdir -p "$LOG_DIR"

echo "=========================================="
echo "  启动智能健身指导系统"
echo "=========================================="

# 1. MySQL
echo -n "[MySQL]    "
service mysql start 2>/dev/null && echo "已启动" || echo "已在运行"

# 2. Redis
echo -n "[Redis]    "
service redis-server start 2>/dev/null && echo "已启动" || echo "已在运行"

# 3. FastAPI 后端
echo -n "[Backend]  "
if pgrep -f "uvicorn app.main:app" > /dev/null; then
    echo "已在运行"
else
    cd "$PROJ_DIR/backend"
    nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2 \
        > "$LOG_DIR/backend.log" 2>&1 &
    echo "已启动 (PID: $!, 日志: $LOG_DIR/backend.log)"
fi

# 4. Nginx
echo -n "[Nginx]    "
service nginx start 2>/dev/null && echo "已启动" || (service nginx restart && echo "已重启")

echo ""
echo "=========================================="
echo "  所有服务已启动"
echo "=========================================="
echo ""
echo "  访问方式: AutoDL 控制台 → 自定义服务"
echo "  API 文档: 自定义服务地址/api/docs"
echo ""
echo "  查看后端日志: tail -f $LOG_DIR/backend.log"
echo ""
