# 一键下载并预处理 ST-GCN 训练数据 (Windows PowerShell)
# 数据源: HuggingFace RickyRiccio/Real_Time_Exercise_Recognition_Dataset (270 视频)
# 走 hf-mirror.com 国内镜像
#
# 使用前提: 已激活后端虚拟环境 (.\venv\Scripts\Activate.ps1)
# 用法:
#   cd D:\GymProject
#   powershell -ExecutionPolicy Bypass -File deploy\windows\download_dataset.ps1

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path "$PSScriptRoot\..\..").Path
$RawDir = Join-Path $ProjectRoot "ai\data\raw_videos"
$ProcessedDir = Join-Path $ProjectRoot "ai\data\processed"
$SyntheticDir = Join-Path $ProjectRoot "ai\data\synthetic"

New-Item -ItemType Directory -Force -Path $RawDir, $ProcessedDir, $SyntheticDir | Out-Null

Write-Host "===== [1/3] 检查 / 安装依赖 =====" -ForegroundColor Cyan
python -c "import huggingface_hub" 2>$null
if ($LASTEXITCODE -ne 0) { pip install -q huggingface_hub }
python -c "import mediapipe, cv2, numpy" 2>$null
if ($LASTEXITCODE -ne 0) { pip install -q mediapipe opencv-python-headless numpy }

Write-Host ""
Write-Host "===== [2/3] 下载数据集（约 1-2GB，走 hf-mirror.com） =====" -ForegroundColor Cyan
$env:HF_ENDPOINT = "https://hf-mirror.com"

$pyDownload = @"
from huggingface_hub import snapshot_download
target = r'$RawDir'
print(f'正在下载到: {target}')
snapshot_download(
    repo_id='RickyRiccio/Real_Time_Exercise_Recognition_Dataset',
    repo_type='dataset',
    local_dir=target,
    local_dir_use_symlinks=False,
)
print('数据集下载完成')
"@
$pyDownload | python -

Write-Host ""
Write-Host "===== [3/3] 提取关键点 + 数据增强 =====" -ForegroundColor Cyan

$TmpFlat = Join-Path $ProjectRoot "ai\data\_flat_videos"
New-Item -ItemType Directory -Force -Path $TmpFlat | Out-Null

Get-ChildItem -Path $RawDir -Recurse -Include *.mp4, *.avi, *.mov -File | ForEach-Object {
    $dest = Join-Path $TmpFlat $_.Name
    if (-not (Test-Path $dest)) { Copy-Item $_.FullName $dest }
}
$videoCount = (Get-ChildItem $TmpFlat).Count
Write-Host "找到 $videoCount 个视频文件，开始提取关键点..." -ForegroundColor Yellow

Push-Location (Join-Path $ProjectRoot "ai")
try {
    python preprocessing\video_to_keypoints.py --input_dir $TmpFlat --output_dir $ProcessedDir
    Write-Host ""
    Write-Host "正在做 3x 数据增强 -> $SyntheticDir" -ForegroundColor Yellow
    python preprocessing\augmentation.py --input_dir $ProcessedDir --output_dir $SyntheticDir --n_augments 3
} finally {
    Pop-Location
    Remove-Item -Recurse -Force $TmpFlat -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "===== 完成 =====" -ForegroundColor Green
Write-Host "原始关键点: $ProcessedDir"
Write-Host "增强后训练集: $SyntheticDir"
Write-Host "下一步可执行: python training\train.py --data_dir $SyntheticDir --epochs 50"
