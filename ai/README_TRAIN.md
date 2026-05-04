# 客户端 GPU 重训指南（ST-GCN）

> 本文面向已经收到 `gym_dataset_processed.zip` / `gym_dataset_videos.zip` 的客户端机器（Windows 11 + 单卡 4GB+ 显存即可）。
>
> **重训不是必须步骤**：仓库里已经随 `ai/checkpoints/stgcn.onnx` 下发了训练好的 2 类（squat / pushup）模型，直接部署就能用。本文用于想自己重训或扩展到 5 类动作的同学。

---

## 0. 隔离原则（请严格执行）

**绝对不要在后端 `backend\venv` 里安装 PyTorch！** PyTorch + CUDA 包合计 ~3GB，会把后端环境彻底污染。

- 后端 `D:\GymProject\backend\venv\` —— 只装 FastAPI + onnxruntime（已存在，不动）
- 训练用 `D:\GymProject\ai\.venv_train\` —— 本文新建的独立环境，装 PyTorch CUDA 版

两套环境互不干扰，重训完直接删掉 `.venv_train` 也不影响线上后端。

---

## 1. 数据准备

将我们打好的两个 zip 解压到位：

```powershell
# 解压关键点（必需，~700MB 解压后）
Expand-Archive -Path "$HOME\Downloads\gym_dataset_processed.zip" -DestinationPath "D:\GymProject\ai\data\" -Force

# 可选：如想自己重跑 MediaPipe 关键点提取，再解压视频包
Expand-Archive -Path "$HOME\Downloads\gym_dataset_videos.zip" -DestinationPath "D:\GymProject\ai\data\raw_videos\" -Force
```

解压后目录结构：

```
D:\GymProject\ai\data\
├── _DATASET_INFO.txt           # 数据集说明
├── processed\                  # 206 个 MediaPipe 关键点 JSON（原始）
└── synthetic\                  # 824 个 JSON（206 原始 + 618 三倍增强），训练用这个
```

数据集包含 5 类动作：squat、pushup、bicepscurl、hammercurl、shoulderpress。

---

## 2. 创建独立训练 venv

```powershell
cd D:\GymProject\ai

# 用 Python 3.10/3.11/3.12 都可以；这里以系统默认 python 为例
python -m venv .venv_train

# 激活
.\.venv_train\Scripts\Activate.ps1
```

激活后命令行前面会出现 `(.venv_train)` 前缀，确认 `where python` 指向 `D:\GymProject\ai\.venv_train\Scripts\python.exe`。

---

## 3. 安装 CUDA 版 PyTorch

> 4GB 显存机器（如 GTX 1650 / RTX 3050 Laptop / T500 等）**完全够用**，本任务峰值显存 < 1GB。

```powershell
# CUDA 12.1 版 PyTorch（驱动 ≥ 525 即可）
pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121

# 其余依赖（numpy / scipy / mediapipe / opencv / sklearn / matplotlib / onnx / onnxruntime）
pip install -r requirements.txt
```

如下载慢，加镜像：

```powershell
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

---

## 4. 验证 GPU 可用

```powershell
python -c "import torch; print('torch:', torch.__version__); print('cuda:', torch.cuda.is_available()); print('device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

期望输出：

```
torch: 2.5.1+cu121
cuda: True
device: NVIDIA GeForce ... (你的显卡名)
```

`cuda: False` 说明驱动版本太低或 venv 装错；先升 NVIDIA 驱动到 ≥ 525。

---

## 5. 启动训练

### 方案 A：保持 2 类（squat / pushup），与现有 ONNX 等价

```powershell
cd D:\GymProject\ai
python training\train.py `
  --data_dir data\synthetic `
  --epochs 50 `
  --batch_size 16 `
  --num_classes 2
```

`dataset.py` 默认只加载 `squat` 和 `pushup` 两类样本（约 372 个），其它 3 类自动过滤。预期 5-10 分钟内结束，验证集准确率 90%+ 是合理水平。

### 方案 B：扩展到 5 类（squat / pushup / bicepscurl / hammercurl / shoulderpress）

需要先改 [training/dataset.py](training/dataset.py) 第 22 行：

```python
ACTION_TYPES = ["squat", "pushup", "bicepscurl", "hammercurl", "shoulderpress"]
```

再训：

```powershell
python training\train.py `
  --data_dir data\synthetic `
  --epochs 80 `
  --batch_size 16 `
  --num_classes 5
```

> **注意**：扩到 5 类后，后端 `backend\app\services\` 下的 ST-GCN 调用代码（如 label 映射）也需要相应更新，否则前端只会拿到 0/1 标签。**如果不打算改后端，建议保持方案 A。**

### 4GB 显存的小调优

默认 `batch_size=16` + `seq_len=64` 显存占用约 600MB-1GB，绝大多数 4GB 卡没问题。如果跑爆 OOM（极少），把 batch_size 降到 8：

```powershell
python training\train.py --data_dir data\synthetic --batch_size 8 --epochs 50
```

---

## 6. 训练产物

训练脚本默认输出到 `..\checkpoints\` 目录：

```
D:\GymProject\ai\checkpoints\
├── best_model.pth    # 验证集最高准确率的权重
├── final_model.pth   # 最后一个 epoch 的权重
└── stgcn.onnx        # ← 后端实际加载的文件（下一步生成）
```

---

## 7. 导出 ONNX 给后端使用

```powershell
cd D:\GymProject\ai
python evaluation\export_onnx.py `
  --model_path ..\checkpoints\best_model.pth `
  --output_path ..\checkpoints\stgcn.onnx `
  --num_classes 2     # 5 类训练时改成 5
```

输出 `stgcn.onnx`（约 4MB）。

> **替换前先备份**：`Copy-Item ..\checkpoints\stgcn.onnx ..\checkpoints\stgcn.onnx.bak`

---

## 8. 重启后端验证

```powershell
# 后端窗口按 Ctrl+C 退出
cd D:\GymProject\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

访问 `http://localhost:6006/api/docs` 调用 `GET /api/ai/info`，应能看到新模型大小。

---

## 9. 训练完成后清理（可选）

如果重训只是一次性任务，训练完可以删掉训练 venv 节省磁盘：

```powershell
deactivate
Remove-Item -Recurse -Force D:\GymProject\ai\.venv_train
# 数据保留与否随意
# Remove-Item -Recurse -Force D:\GymProject\ai\data\synthetic
```

---

## 10. 常见问题

| 现象 | 排查方向 |
|------|---------|
| `cuda: False` | NVIDIA 驱动 < 525 / 装的是 cpu 版 torch（`pip uninstall torch torchvision` 重装 cu121 版） |
| `OutOfMemoryError` | `--batch_size 8` 或 `--seq_len 32` |
| `loss` 不下降 | 学习率换小 `--lr 0.0005`，或检查 ACTION_TYPES 与样本目录是否对应 |
| 训练完前端识别还是不准 | 后端要重启；ONNX 文件没替换；num_classes 不一致 |
| 想看训练曲线 | matplotlib 已装好，可自己加 logging 到 tensorboard / csv |

---

## Linux 同样适用

把 PowerShell 命令换成 bash、`\` 换成 `/`、`Activate.ps1` 换成 `source .venv_train/bin/activate` 即可。
