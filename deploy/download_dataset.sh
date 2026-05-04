#!/bin/bash
# 一键下载并预处理 ST-GCN 训练数据 (Linux / macOS / AutoDL / WSL)
# 数据源: HuggingFace RickyRiccio/Real_Time_Exercise_Recognition_Dataset (270 视频)
# 走 hf-mirror.com 国内镜像，无需翻墙

set -e

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RAW_DIR="$PROJECT_ROOT/ai/data/raw_videos"
PROCESSED_DIR="$PROJECT_ROOT/ai/data/processed"
SYNTHETIC_DIR="$PROJECT_ROOT/ai/data/synthetic"

mkdir -p "$RAW_DIR" "$PROCESSED_DIR" "$SYNTHETIC_DIR"

echo "===== [1/3] 检查 / 安装依赖 ====="
python3 -c "import huggingface_hub" 2>/dev/null || pip install -q huggingface_hub
python3 -c "import mediapipe, cv2, numpy" 2>/dev/null || pip install -q mediapipe opencv-python-headless numpy

echo
echo "===== [2/3] 下载数据集（约 1-2GB，走 hf-mirror.com） ====="
export HF_ENDPOINT="https://hf-mirror.com"

python3 - <<PYEOF
import os
from huggingface_hub import snapshot_download
target = "$RAW_DIR"
print(f"正在下载到: {target}")
snapshot_download(
    repo_id="RickyRiccio/Real_Time_Exercise_Recognition_Dataset",
    repo_type="dataset",
    local_dir=target,
    local_dir_use_symlinks=False,
)
print("数据集下载完成")
PYEOF

echo
echo "===== [3/3] 提取关键点 + 数据增强 ====="
cd "$PROJECT_ROOT/ai"

# 把所有视频集中处理（HF 仓库可能按子目录组织，这里递归扫）
TMP_FLAT="$PROJECT_ROOT/ai/data/_flat_videos"
mkdir -p "$TMP_FLAT"
find "$RAW_DIR" -type f \( -iname "*.mp4" -o -iname "*.avi" -o -iname "*.mov" \) -exec cp -n {} "$TMP_FLAT/" \;

VIDEO_COUNT=$(ls -1 "$TMP_FLAT" | wc -l)
echo "找到 $VIDEO_COUNT 个视频文件，开始提取关键点..."

python3 preprocessing/video_to_keypoints.py \
  --input_dir "$TMP_FLAT" \
  --output_dir "$PROCESSED_DIR"

echo
echo "正在做 3x 数据增强 -> $SYNTHETIC_DIR"
python3 preprocessing/augmentation.py \
  --input_dir "$PROCESSED_DIR" \
  --output_dir "$SYNTHETIC_DIR" \
  --n_augments 3

rm -rf "$TMP_FLAT"

echo
echo "===== 完成 ====="
echo "原始关键点: $PROCESSED_DIR"
echo "增强后训练集: $SYNTHETIC_DIR"
echo "下一步可执行: python3 training/train.py --data_dir $SYNTHETIC_DIR --epochs 50"
