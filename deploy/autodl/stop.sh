#!/bin/bash
# ============================================================
# AutoDL 停止所有服务
# ============================================================

echo "=========================================="
echo "  停止智能健身指导系统"
echo "=========================================="

echo -n "[Nginx]    "
service nginx stop 2>/dev/null && echo "已停止" || echo "未在运行"

echo -n "[Backend]  "
pkill -f "uvicorn app.main:app" 2>/dev/null && echo "已停止" || echo "未在运行"

echo -n "[Redis]    "
service redis-server stop 2>/dev/null && echo "已停止" || echo "未在运行"

echo -n "[MySQL]    "
service mysql stop 2>/dev/null && echo "已停止" || echo "未在运行"

echo ""
echo "  所有服务已停止"
echo ""
