# 基于体态分析的智能健身指导系统

实时人体姿态估计 + 运动生物力学规则引擎 + 时序动作分类模型，为用户提供科学的健身动作指导。

## 系统架构

```
┌─────────────────────────────────────────────────────┐
│                   前端 (Vue 3)                       │
│  Element Plus + ECharts + MediaPipe JS + Canvas     │
│  实时骨骼叠加 / 数据可视化 / 语音反馈                   │
├─────────────────────────────────────────────────────┤
│                   后端 (FastAPI)                      │
│  RESTful API + WebSocket 实时分析                     │
│  JWT 认证 / 用户管理 / 训练记录 / 计划管理              │
├─────────────────────────────────────────────────────┤
│                   AI 服务层                           │
│  MediaPipe Pose (33 关键点检测)                       │
│  规则引擎 (关节角度 / 对称性 / 重心)                    │
│  ST-GCN 时序分类模型 (动作质量评估)                     │
├─────────────────────────────────────────────────────┤
│                   数据层                              │
│  MySQL 8.0 + Redis 7 + 本地文件存储                   │
├─────────────────────────────────────────────────────┤
│                   部署                                │
│  Docker Compose / Nginx 反向代理                      │
└─────────────────────────────────────────────────────┘
```

## 项目结构

```
GymProject/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── api/                # 路由层 (auth, users, training, plans, analysis)
│   │   ├── models/             # SQLAlchemy 数据模型
│   │   ├── schemas/            # Pydantic 请求/响应模型
│   │   ├── services/           # AI 服务 (姿态估计, 规则引擎, 反馈生成)
│   │   ├── utils/              # 工具 (JWT认证, 密码加密)
│   │   ├── config.py           # 配置管理
│   │   ├── database.py         # 数据库连接
│   │   └── main.py             # 应用入口
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # Vue 3 + TypeScript 前端
│   ├── src/
│   │   ├── api/                # API 请求封装
│   │   ├── views/              # 页面 (仪表盘, 实时分析, 训练记录, 计划)
│   │   ├── layouts/            # 布局组件
│   │   ├── stores/             # Pinia 状态管理
│   │   └── router/             # 路由配置
│   ├── Dockerfile
│   └── nginx.conf
├── ai/                         # AI 模型模块
│   ├── models/                 # ST-GCN 模型定义
│   ├── training/               # 数据集 + 训练脚本
│   └── evaluation/             # 模型导出 (ONNX)
├── deploy/                     # 部署配置
│   └── mysql/init.sql          # 数据库初始化
├── docker-compose.yml          # 一键部署
└── README.md
```

## 支持的动作

| 动作 | 评估维度 |
|------|----------|
| 深蹲 (Squat) | 膝关节角度、膝盖与脚尖关系、脊柱倾斜、左右对称性 |
| 俯卧撑 (Push-up) | 肘关节角度、身体直线度、核心稳定性 |
| 平板支撑 (Plank) | 身体直线度、肩肘对齐、头部位置 |
| 弓步蹲 (Lunge) | 前后腿角度、膝盖位置、躯干直立度 |

## AutoDL 部署

### 部署步骤（只需 3 条命令）

```bash
# 1. 上传代码到 AutoDL（或用 git clone）
cd /root/autodl-tmp
# 把项目上传到这里，目录名为 GymProject

# 2. 一键安装环境（首次运行，约 3-5 分钟）
cd /root/autodl-tmp/GymProject
bash deploy/autodl/setup.sh

# 3. 启动所有服务
bash deploy/autodl/start.sh
```

**搞定。** 去 AutoDL 控制台点「自定义服务」即可访问系统。

### 日常运维命令

```bash
cd /root/autodl-tmp/GymProject

bash deploy/autodl/status.sh     # 查看服务状态
bash deploy/autodl/start.sh      # 启动服务
bash deploy/autodl/stop.sh       # 停止服务
bash deploy/autodl/restart.sh    # 重启服务

tail -f /root/autodl-tmp/gym-data/logs/backend.log   # 查看后端日志
```

### AI 模型训练（AutoDL GPU 加速）

```bash
cd /root/autodl-tmp/GymProject/ai
pip install -r requirements.txt

# 生成测试数据
python training/dataset.py

# 用 GPU 训练 ST-GCN
python training/train.py --data_dir /root/autodl-tmp/data/synthetic --epochs 100

# 导出 ONNX + 量化
python evaluation/export_onnx.py --model_path /root/autodl-tmp/checkpoints/best_model.pth
python evaluation/quantize.py dynamic --input /root/autodl-tmp/checkpoints/stgcn.onnx
```

### AutoDL 注意事项

1. **端口 6006**：AutoDL 的自定义服务固定走 6006，Nginx 已配好监听此端口
2. **持久存储**：所有数据存在 `/root/autodl-tmp/`，实例关机后不丢失
3. **实例重启后**：需要重新运行 `bash deploy/autodl/start.sh`
4. **省钱**：不用时关机，AutoDL 关机后不计费（数据保留）

### 腾讯云轻量服务器部署（备选方案）

如需长期稳定运行，也可以用腾讯云轻量应用服务器（2核2G）：

```bash
scp -r GymProject root@你的服务器IP:/root/
ssh root@你的服务器IP
cd /root/GymProject
bash deploy/setup-server.sh      # 初始化 (Swap + Docker + 防火墙)
vi .env                          # 改数据库密码
docker compose up -d --build     # Docker 一键启动
```

## 本地开发

### 后端

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env       # 修改数据库连接信息
uvicorn app.main:app --reload --port 8000
```

### 前端

```bash
cd frontend
npm install
npm run dev                # 访问 http://localhost:3000
```

### AI 模型训练

```bash
cd ai
pip install -r requirements.txt

# 生成测试数据
python training/dataset.py

# 训练模型
python training/train.py --data_dir ../data/synthetic --epochs 50

# 导出 ONNX
python evaluation/export_onnx.py --model_path ../checkpoints/best_model.pth
```

## API 文档

启动后端后访问: `http://localhost:8000/docs` (Swagger UI)

## 技术栈

- **前端**: Vue 3 + TypeScript + Element Plus + ECharts + Vite
- **后端**: Python + FastAPI + SQLAlchemy + asyncmy
- **AI**: MediaPipe Pose + ST-GCN (PyTorch) + ONNX Runtime
- **数据库**: MySQL 8.0 + Redis 7
- **存储**: 本地文件存储
- **部署**: AutoDL / Docker Compose + Nginx
