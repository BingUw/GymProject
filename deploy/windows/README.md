# 智能健身指导系统 — Windows 本地部署指南

> 本文档适用于将 AutoDL 上的项目完整迁移到 **Windows 10/11** 本地运行。

---

## 云服务器配置要求

> 以下配置适用于购买 **Windows Server 云服务器**（阿里云 ECS、腾讯云 CVM、华为云 ECS 等）来部署本项目。

### 最低配置（可运行）

| 项目 | 规格 | 说明 |
|------|------|------|
| **操作系统** | Windows Server 2019 / 2022（64 位） | 推荐 2022 Datacenter |
| **CPU** | 2 核 | 满足基本运行 |
| **内存** | 4 GB | MySQL + Redis + 后端最低需求 |
| **系统盘** | 50 GB SSD | 操作系统 + 运行环境 |
| **数据盘** | 20 GB SSD | 项目代码 + 模型 + 用户数据 |
| **公网带宽** | 3 Mbps | 1–2 人同时访问 |

### 推荐配置（流畅运行）

| 项目 | 规格 | 说明 |
|------|------|------|
| **操作系统** | Windows Server 2022（64 位） | |
| **CPU** | 4 核 | 支持多用户并发 + 实时推理 |
| **内存** | 8 GB | 后端推理 + 数据库充裕运行 |
| **系统盘** | 50 GB SSD | 操作系统 + 运行环境 |
| **数据盘** | 50 GB SSD | 项目 + 模型 + 上传视频 + 预留扩展 |
| **公网带宽** | 5 Mbps | 3–5 人同时访问，视频流畅 |
| **GPU** | 无需购买 | INT8 量化模型 CPU 推理延迟 <10ms |

### 各服务资源占用明细

| 服务 | CPU 占用 | 内存占用 | 磁盘占用 |
|------|---------|---------|---------|
| Windows Server 系统本身 | ~0.5 核 | ~1.5 GB | ~15 GB |
| MySQL 8.0 | ~0.2 核 | ~200 MB | ~500 MB |
| Redis | 极低 | ~30 MB | ~5 MB |
| Nginx | 极低 | ~5 MB | ~5 MB |
| FastAPI 后端（MediaPipe + ONNX 推理） | ~0.5–1 核（推理时） | ~800 MB – 1.5 GB | ~2 GB |
| Node.js 构建（仅部署时） | ~2 核（峰值） | ~500 MB | ~300 MB |
| ST-GCN 模型文件 | — | — | INT8: 1 MB / FP32: 4 MB |
| **运行时合计** | **约 1.5 – 2.5 核** | **约 2.5 – 3.5 GB** | **约 18 GB** |

### 带宽选择参考

| 并发用户数 | 推荐带宽 | 说明 |
|-----------|---------|------|
| 1–2 人 | 3 Mbps | 个人使用 / 答辩演示 |
| 3–5 人 | 5 Mbps | 小组协作测试 |
| 5–10 人 | 10 Mbps | 课程演示 / 多人同时使用 |

> 带宽主要消耗在前端页面加载（首次约 2–3 MB）和实时分析的 WebSocket 帧数据传输（每帧关键点约 2 KB）。视频不经过服务器，由浏览器本地摄像头直接采集。

### 云服务商机型参考

| 云服务商 | 推荐机型 | 配置 | 参考月费 |
|---------|---------|------|---------|
| **阿里云** | ecs.s6-c1m2.xlarge | 4 核 8 GB | ~200–300 元/月 |
| **腾讯云** | S5.LARGE8 | 4 核 8 GB | ~200–300 元/月 |
| **华为云** | s6.xlarge.2 | 4 核 8 GB | ~200–300 元/月 |

> 以上为按量/包年包月参考价，实际以官网为准。新用户通常有首购优惠。

### 关键说明

- **不需要 GPU 云服务器**：ST-GCN 模型已做 INT8 量化（1 MB），CPU 推理延迟 <10ms，完全满足实时性要求
- **模型训练已完成**：本地部署直接使用导出的 ONNX 模型文件，无需重新训练
- **摄像头在客户端**：实时分析使用用户浏览器端的摄像头，服务器不需要摄像头
- **Windows Server 许可证**：云服务商购买时选择 Windows 镜像会自动包含许可证费用

---

## 目录

1. [环境准备](#1-环境准备)
2. [拷贝项目文件到本地](#2-拷贝项目文件到本地)
3. [安装并配置 MySQL](#3-安装并配置-mysql)
4. [安装并启动 Redis](#4-安装并启动-redis)
5. [安装后端 Python 依赖](#5-安装后端-python-依赖)
6. [配置后端环境变量](#6-配置后端环境变量)
7. [构建前端](#7-构建前端)
8. [安装并配置 Nginx](#8-安装并配置-nginx)
9. [启动所有服务](#9-启动所有服务)
10. [验证部署](#10-验证部署)
11. [常见问题](#11-常见问题)

---

## 1. 环境准备

### 1.1 安装 Python 3.10+

1. 下载：https://www.python.org/downloads/
   - 选择 **Windows installer (64-bit)**，推荐 Python 3.10.x 或 3.11.x
2. 运行安装程序：
   - **✅ 务必勾选底部的 `Add Python 3.x to PATH`**
   - 点击 `Install Now`（默认安装即可）
3. 验证安装（打开 PowerShell）：

```powershell
python --version
# 预期输出：Python 3.10.x 或更高

pip --version
# 预期输出：pip 23.x from ...
```

> 如果 `python` 命令无效，尝试 `python3 --version`。若仍无效说明未加入 PATH，需要重新安装并勾选 `Add to PATH`。

### 1.2 安装 Node.js 18+

1. 下载：https://nodejs.org/zh-cn/download/
   - 选择 **LTS 版本**（推荐 18.x 或 20.x），下载 **Windows Installer (.msi)** 64-bit
2. 运行安装程序：
   - 全部 `Next` 默认安装即可（会自动添加到 PATH）
   - 如果弹出 "Tools for Native Modules" 页面，可以 **不勾选**
3. 验证安装：

```powershell
node --version
# 预期输出：v18.x.x 或 v20.x.x

npm --version
# 预期输出：9.x 或 10.x
```

> 如果 npm 下载慢，安装完后配置淘宝镜像：
> ```powershell
> npm config set registry https://registry.npmmirror.com
> ```

### 1.3 安装 MySQL 8.0

1. 下载：https://dev.mysql.com/downloads/installer/
   - 选择 **mysql-installer-community-8.0.x.msi**（约 300MB 的完整版）
   - 页面底部点击 `No thanks, just start my download` 跳过登录
2. 运行安装程序：
   - 安装类型选 **Server only**
   - Config Type 保持 `Development Computer`
   - **Authentication Method** 选择 `Use Legacy Authentication Method`（兼容性更好）
   - 设置 Root 密码为 **`gym_fitness_2026`**（与本项目配置保持一致）
   - Windows Service Name 保持默认 `MySQL80`，勾选 `Start the MySQL Server at System Startup`
   - 点击 `Execute` 完成配置
3. 将 MySQL 加入 PATH（安装程序不会自动添加）：

```powershell
# 以管理员身份运行 PowerShell，执行以下命令将 MySQL bin 目录加入系统 PATH
[System.Environment]::SetEnvironmentVariable(
    "Path",
    [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";C:\Program Files\MySQL\MySQL Server 8.0\bin",
    "Machine"
)
```

> 执行后 **关闭并重新打开 PowerShell** 使 PATH 生效。

4. 验证安装：

```powershell
mysql --version
# 预期输出：mysql  Ver 8.0.x for Win64 on x86_64

# 测试能否连接
mysql -u root -pgym_fitness_2026 -e "SELECT VERSION();"
# 预期输出：8.0.x
```

### 1.4 安装 Redis

1. 下载：https://github.com/tporadowski/redis/releases
   - 下载最新的 **Redis-x64-x.x.x.msi** 安装包
2. 运行安装程序：
   - 勾选 `Add the Redis installation folder to the PATH`
   - 勾选 `Add Windows Firewall rule`（可选）
   - 端口保持默认 `6379`
   - 安装完成后 Redis 会自动作为 Windows 服务启动
3. 验证安装：

```powershell
redis-cli ping
# 预期输出：PONG
```

> 如果返回 "无法识别 redis-cli"，手动将 Redis 安装路径（默认 `C:\Program Files\Redis`）加入 PATH：
> ```powershell
> [System.Environment]::SetEnvironmentVariable(
>     "Path",
>     [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";C:\Program Files\Redis",
>     "Machine"
> )
> ```
> 然后重新打开 PowerShell。

### 1.5 安装 Nginx

1. 下载：https://nginx.org/en/download.html
   - 在 **Stable version** 区域，点击 **nginx/Windows-x.x.x** 下载 zip 包
2. 解压到 `C:\nginx`：

```powershell
# 假设 zip 下载到了 Downloads 目录
Expand-Archive -Path "$HOME\Downloads\nginx-*.zip" -DestinationPath "C:\"
# 解压后会生成 C:\nginx-x.x.x 目录，重命名为 C:\nginx
Rename-Item "C:\nginx-*" "C:\nginx"
```

或者手动操作：右键 zip → 解压到 `C:\`，然后把 `C:\nginx-x.x.x` 文件夹重命名为 `C:\nginx`。

3. 验证安装：

```powershell
C:\nginx\nginx.exe -v
# 预期输出：nginx version: nginx/1.x.x
```

### 1.6 安装 Git（可选）

如果需要通过 Git 管理代码，可以安装 Git：

1. 下载：https://git-scm.com/download/win
2. 运行安装程序，全部默认 `Next` 即可
3. 验证：

```powershell
git --version
# 预期输出：git version 2.x.x.windows.x
```

### 1.7 环境总检查

所有软件安装完成后，**打开一个新的 PowerShell 窗口**，运行以下命令一次性验证：

```powershell
Write-Host "====== 环境检查 ======" -ForegroundColor Cyan

Write-Host "`n[Python]" -ForegroundColor Yellow
python --version

Write-Host "`n[Node.js]" -ForegroundColor Yellow
node --version

Write-Host "`n[npm]" -ForegroundColor Yellow
npm --version

Write-Host "`n[MySQL]" -ForegroundColor Yellow
mysql --version

Write-Host "`n[Redis]" -ForegroundColor Yellow
redis-cli ping

Write-Host "`n[Nginx]" -ForegroundColor Yellow
C:\nginx\nginx.exe -v

Write-Host "`n====== 检查完成 ======" -ForegroundColor Cyan
```

预期输出：

```
====== 环境检查 ======

[Python]
Python 3.10.x

[Node.js]
v18.x.x

[npm]
9.x.x

[MySQL]
mysql  Ver 8.0.x for Win64 on x86_64

[Redis]
PONG

[Nginx]
nginx version: nginx/1.x.x

====== 检查完成 ======
```

全部通过后，进入下一步。

---

## 2. 拷贝项目文件到本地

将 AutoDL 上的两个目录下载到本地。推荐使用 **SCP** 或 AutoDL 控制台的文件下载功能。

### 方式一：AutoDL 控制台下载

1. 在 AutoDL 控制台 → 实例 → 文件管理
2. 将 `/root/autodl-tmp/GymProject` 和 `/root/autodl-tmp/gym-data` 分别打包下载

### 方式二：SCP 命令（需要 SSH 端口）

```powershell
# 在 Windows PowerShell 中执行（替换 <HOST> 和 <PORT> 为你的 AutoDL SSH 信息）
scp -P <PORT> -r root@<HOST>:/root/autodl-tmp/GymProject D:\GymProject
scp -P <PORT> -r root@<HOST>:/root/autodl-tmp/gym-data D:\gym-data
```

### 最终目录结构

```
D:\
├── GymProject\          ← 项目代码
│   ├── ai\              ← AI 模型 & 训练脚本
│   │   └── checkpoints\ ← ONNX 模型文件
│   ├── backend\         ← FastAPI 后端
│   ├── frontend\        ← Vue.js 前端
│   └── deploy\          ← 部署配置
└── gym-data\            ← 运行时数据
    ├── uploads\         ← 用户上传文件
    └── logs\            ← 日志目录
```

> **重要**：路径中不要包含中文或空格。

---

## 3. 安装并配置 MySQL

### 3.1 启动 MySQL 服务

MySQL 安装后一般会自动启动。打开 PowerShell 验证：

```powershell
# 检查服务是否运行
Get-Service mysql*
```

如果服务未启动：

```powershell
net start MySQL80
```

### 3.2 创建数据库并导入表结构

打开 PowerShell，执行：

```powershell
# 登录 MySQL（输入安装时设置的 root 密码）
mysql -u root -p
```

在 MySQL 命令行中执行：

```sql
-- 创建数据库
CREATE DATABASE IF NOT EXISTS gym_fitness CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 退出
EXIT;
```

导入表结构：

```powershell
mysql -u root -pgym_fitness_2026 gym_fitness < D:\GymProject\deploy\mysql\init.sql
```

> 如果你的 root 密码不是 `gym_fitness_2026`，请替换为你自己的密码。

---

## 4. 安装并启动 Redis

Redis 安装后一般自动作为 Windows 服务运行。验证：

```powershell
redis-cli ping
# 应返回：PONG
```

如果未启动：

```powershell
net start Redis
```

---

## 5. 安装后端 Python 依赖

### 5.1 创建虚拟环境

```powershell
cd D:\GymProject\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> 如果出现 "无法加载文件...因为在此系统上禁止运行脚本" 的错误，先执行：
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### 5.2 安装依赖

```powershell
pip install -r requirements.txt
```

> **注意**：`mediapipe` 和 `torch` 包比较大，安装可能需要几分钟。如果下载慢，可以使用清华镜像源：
> ```powershell
> pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
> ```

---

## 6. 配置后端环境变量

在 `D:\GymProject\backend\` 目录下创建 `.env` 文件：

```powershell
cd D:\GymProject\backend
```

用记事本或 VS Code 创建 `.env` 文件，写入以下内容：

```env
DATABASE_URL=mysql+asyncmy://root:gym_fitness_2026@localhost:3306/gym_fitness
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-random-secret-key-change-this-to-a-long-random-string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
UPLOAD_DIR=D:/gym-data/uploads
```

> **说明**：
> - `DATABASE_URL` 中的密码替换为你的 MySQL root 密码
> - `SECRET_KEY` 建议替换为一个随机长字符串，可以用以下命令生成：
>   ```powershell
>   python -c "import secrets; print(secrets.token_hex(32))"
>   ```
> - `UPLOAD_DIR` 使用 **正斜杠** `/`，不要用反斜杠 `\`

创建数据目录：

```powershell
mkdir D:\gym-data\uploads -Force
mkdir D:\gym-data\logs -Force
```

---

## 7. 构建前端

```powershell
cd D:\GymProject\frontend
npm install
npm run build
```

构建成功后会在 `D:\GymProject\frontend\dist\` 生成静态文件。

> 如果 npm 下载慢，可以先切换淘宝镜像：
> ```powershell
> npm config set registry https://registry.npmmirror.com
> ```

---

## 8. 安装并配置 Nginx

### 8.1 解压 Nginx

将下载的 Nginx zip 包解压到 `C:\nginx`，确保目录结构为：

```
C:\nginx\
├── conf\
│   └── nginx.conf
├── html\
├── logs\
└── nginx.exe
```

### 8.2 修改 Nginx 配置

用文本编辑器打开 `C:\nginx\conf\nginx.conf`，将 **全部内容** 替换为：

```nginx
worker_processes  1;

events {
    worker_connections  1024;
}

http {
    include       mime.types;
    default_type  application/octet-stream;
    sendfile      on;
    keepalive_timeout  65;
    client_max_body_size 200M;

    server {
        listen       6006;
        server_name  localhost;
        root         D:/GymProject/frontend/dist;
        index        index.html;

        # 前端 SPA 路由
        location / {
            try_files $uri $uri/ /index.html;
        }

        # 后端 API 代理
        location /api/ {
            proxy_pass http://127.0.0.1:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_read_timeout 300s;
        }

        # WebSocket 实时分析代理
        location /api/analysis/ws/ {
            proxy_pass http://127.0.0.1:8000;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_read_timeout 3600s;
        }

        # 上传文件访问
        location /uploads/ {
            alias D:/gym-data/uploads/;
        }

        gzip on;
        gzip_types text/plain text/css application/json application/javascript text/xml;
        gzip_min_length 1000;
    }
}
```

> **注意**：Nginx 配置中的路径使用 **正斜杠** `/`。如果你的项目放在其他盘符/路径，请对应修改 `root` 和 `alias`。

### 8.3 验证配置

```powershell
cd C:\nginx
.\nginx.exe -t
```

应显示 `syntax is ok` 和 `test is successful`。

---

## 9. 启动所有服务

按以下顺序在 **不同的 PowerShell 窗口** 中启动各服务：

### 9.1 确认 MySQL 和 Redis 已运行

```powershell
# PowerShell 窗口 1
Get-Service mysql*
Get-Service redis*
```

如果未运行：

```powershell
net start MySQL80
net start Redis
```

### 9.2 启动后端（FastAPI）

```powershell
# PowerShell 窗口 2
cd D:\GymProject\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

看到类似以下输出说明启动成功：

```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started parent process [xxxxx]
```

### 9.3 启动 Nginx

```powershell
# PowerShell 窗口 3
cd C:\nginx
.\nginx.exe
```

> Nginx 启动后不会有输出，这是正常的。

---

## 10. 验证部署

### 10.1 访问前端页面

打开浏览器访问：

```
http://localhost:6006
```

应该能看到智能健身指导系统的登录页面。

### 10.2 验证后端 API

访问 API 文档：

```
http://localhost:6006/api/docs
```

或者直接检查健康接口：

```
http://localhost:6006/api/health
```

应返回：

```json
{"status": "ok", "service": "智能健身指导系统"}
```

### 10.3 注册并登录

在前端页面注册一个新账号，然后登录测试功能。

---

## 11. 常见问题

### Q1: `pip install` 安装 mediapipe 或 torch 失败

**解决**：使用清华镜像源重新安装：

```powershell
pip install mediapipe -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install torch torchvision -i https://pypi.tuna.tsinghua.edu.cn/simple
```

如果 torch 需要 GPU 版本（你有 NVIDIA 显卡），去 https://pytorch.org/ 选择对应的安装命令。

### Q2: 后端启动报 `ModuleNotFoundError`

**原因**：未激活虚拟环境。

**解决**：确保执行了 `.\venv\Scripts\Activate.ps1`，命令行前面应出现 `(venv)` 前缀。

### Q3: 前端页面显示空白

**原因**：Nginx 配置中的路径不正确。

**解决**：确认 `C:\nginx\conf\nginx.conf` 中的 `root` 路径指向 `D:/GymProject/frontend/dist`，且该目录中有 `index.html` 文件。

### Q4: API 请求返回 502 Bad Gateway

**原因**：后端服务未启动。

**解决**：确认 PowerShell 窗口 2 中 uvicorn 正在运行。检查 8000 端口是否被占用：

```powershell
netstat -ano | findstr :8000
```

### Q5: WebSocket 连接实时分析失败

**原因**：Nginx 未正确代理 WebSocket。

**解决**：确认 nginx.conf 中包含 WebSocket 的 `location /api/analysis/ws/` 配置块，且 `proxy_http_version 1.1` 和 `Upgrade` 头设置正确。

### Q6: 数据库连接失败

**原因**：MySQL 密码不匹配或服务未启动。

**解决**：
1. 确认 MySQL 服务已启动：`Get-Service mysql*`
2. 确认 `.env` 文件中的密码与 MySQL 安装时设置的 root 密码一致
3. 测试连接：`mysql -u root -p`

### Q7: Redis 连接失败

**解决**：确认 Redis 服务已启动：

```powershell
redis-cli ping
```

如果返回 `PONG` 说明正常。否则启动服务：`net start Redis`

### Q8: Nginx 端口 6006 被占用

**解决**：修改 `nginx.conf` 中的 `listen` 端口为其他值（如 `8080`），然后用新端口访问。

### Q9: PowerShell 提示 "禁止运行脚本"

**解决**：以管理员身份运行 PowerShell，执行：

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Q10: 如何停止所有服务

```powershell
# 停止 Nginx
cd C:\nginx
.\nginx.exe -s stop

# 停止后端：在 uvicorn 运行的 PowerShell 窗口按 Ctrl+C

# 停止 MySQL 和 Redis（如不需要可保持运行）
net stop MySQL80
net stop Redis
```

---

## 快速启动清单

每次开机后，按以下步骤快速启动系统：

```powershell
# 1. 启动 MySQL 和 Redis（通常开机自动启动，若未启动则手动启动）
net start MySQL80
net start Redis

# 2. 启动后端（新开一个 PowerShell 窗口）
cd D:\GymProject\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2

# 3. 启动 Nginx（再开一个 PowerShell 窗口）
cd C:\nginx
.\nginx.exe

# 4. 浏览器访问
# http://localhost:6006
```

---

## 附：目录说明

| 路径 | 说明 |
|------|------|
| `D:\GymProject\backend\` | FastAPI 后端代码 |
| `D:\GymProject\frontend\` | Vue.js 前端代码 |
| `D:\GymProject\frontend\dist\` | 前端构建产物（Nginx 托管） |
| `D:\GymProject\ai\checkpoints\` | ST-GCN ONNX 模型文件 |
| `D:\GymProject\deploy\mysql\init.sql` | 数据库建表 SQL |
| `D:\gym-data\uploads\` | 用户上传文件 |
| `D:\gym-data\logs\` | 后端日志 |
| `D:\GymProject\backend\.env` | 后端环境变量配置 |
| `C:\nginx\conf\nginx.conf` | Nginx 配置 |

---

## 12. 增量升级（推荐计划 + ST-GCN 本地化）

> 本节用于已经按上面流程部署成功的客户机器，新增「摄像头自动落库」「AI 智能推荐健身计划」「ST-GCN 模型本地化」三项能力。无需重建数据库、无需改 Nginx、无需新增表，整体增量约 13 MB + 1 个 Python 包。

### 12.1 覆盖代码与模型

将新版 `GymProject` 同步到 `D:\GymProject`（直接覆盖即可，已修改/新增的文件清单）：

| 文件 | 说明 |
|------|------|
| `frontend/src/views/analysis/RealtimeAnalysis.vue` | 修改：rep 计数 + 停止时静默落库 |
| `frontend/src/views/ai/AIModel.vue` | 重写：AI 健身计划推荐页 |
| `frontend/src/api/index.ts` | 新增 `recommendPlan` / `recommendStatus` |
| `frontend/src/layouts/MainLayout.vue` | 菜单文字：`AI 模型` → `AI 健身计划` |
| `backend/app/schemas/training.py` | 补 3 个可选字段 |
| `backend/app/api/ai_recommend.py` | 新增：DeepSeek 调用 + 本地回退 |
| `backend/app/main.py` | 注册新路由 |
| `backend/app/config.py` | 新增 `DEEPSEEK_*` 配置 |
| `backend/requirements.txt` | 新增 `openai==1.55.0` |
| `ai/checkpoints/*.onnx` `*.pth` | 5 个模型文件（约 13MB） |
| `deploy/windows/download_dataset.ps1` | 可选：训练数据下载脚本 |

> 如果使用 git，直接 `git pull` 即可（模型文件已纳入版本控制）。

### 12.2 安装新增 Python 依赖

```powershell
cd D:\GymProject\backend
.\venv\Scripts\Activate.ps1
pip install openai==1.55.0
# 若网络慢可加镜像源：
# pip install openai==1.55.0 -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 12.3 配置 DeepSeek API Key（可选，但强烈建议）

打开 `D:\GymProject\backend\.env`，**追加**两行：

```env
DEEPSEEK_API_KEY=sk-你的KEY
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

> **不填 KEY 也能跑**：AI 推荐页会自动降级到本地启发式规则引擎，仍然能根据用户身体数据生成计划，仅推荐内容固定一些。
>
> 申请 KEY：https://platform.deepseek.com/api_keys （新用户有免费额度）

### 12.4 重新构建前端 + 重启后端

```powershell
# 重新构建前端
cd D:\GymProject\frontend
npm run build

# 重启后端：在 uvicorn 运行的窗口按 Ctrl+C，然后重新启动
cd D:\GymProject\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

> Nginx 不需要 reload，因为 `frontend\dist\` 内容直接被覆盖了。

### 12.5 验证

1. **训练记录自动保存**：浏览器进入「实时分析」→「开始分析」→ 做几个动作 →「停止分析」→ 应弹出「训练记录已保存」提示 → 进入「训练记录」页应能看到新增条目
2. **ST-GCN 模型本地化**：访问 `http://localhost:6006/api/docs`，调用 `GET /api/ai/info` 应返回 `available: true`、`model_size_mb: 4.07`
3. **AI 健身计划**：左侧菜单「AI 健身计划」→ 选择目标/周期/天数 →「生成 AI 健身计划」→ 右侧应展示完整计划（DeepSeek 已配置时显示「DeepSeek 智能生成」绿色 tag）→ 点「保存为我的训练计划」→ 跳转到训练计划页可看到

### 12.6 训练数据下载（可选，仅演示/重训用）

模型已经训练完毕，**如不需要重训可跳过本步**。如想还原训练流程或需要演示数据集：

```powershell
cd D:\GymProject
.\venv\Scripts\Activate.ps1   # 复用后端虚拟环境
powershell -ExecutionPolicy Bypass -File deploy\windows\download_dataset.ps1
```

脚本会从 `hf-mirror.com` 镜像下载 `RickyRiccio/Real_Time_Exercise_Recognition_Dataset`（约 1-2GB），并自动调用 `video_to_keypoints.py` 提取关键点 + `augmentation.py` 做 3× 增强，输出到 `ai/data/processed/` 与 `ai/data/synthetic/`。

完成后可执行：

```powershell
cd D:\GymProject\ai
python training\train.py --data_dir ..\ai\data\synthetic --epochs 50
```
