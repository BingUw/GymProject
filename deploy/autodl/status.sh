#!/bin/bash
# ============================================================
# AutoDL 查看服务状态
# ============================================================

echo "=========================================="
echo "  服务运行状态"
echo "=========================================="

echo -n "[MySQL]    "
if service mysql status > /dev/null 2>&1; then
    echo "运行中 ✓"
else
    echo "未运行 ✗"
fi

echo -n "[Redis]    "
if redis-cli ping 2>/dev/null | grep -q PONG; then
    echo "运行中 ✓"
else
    echo "未运行 ✗"
fi

echo -n "[Backend]  "
if pgrep -f "uvicorn app.main:app" > /dev/null; then
    PID=$(pgrep -f "uvicorn app.main:app" | head -1)
    echo "运行中 ✓ (PID: $PID)"
else
    echo "未运行 ✗"
fi

echo -n "[Nginx]    "
if service nginx status > /dev/null 2>&1; then
    echo "运行中 ✓"
else
    echo "未运行 ✗"
fi

echo ""
echo "  端口监听:"
ss -tlnp | grep -E ':(3306|6379|8000|6006) ' 2>/dev/null || echo "  (无法获取端口信息)"
echo ""
