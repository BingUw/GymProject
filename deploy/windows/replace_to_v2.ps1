# 智能健身指导系统 — v1 → v2 一键替换脚本 (Windows PowerShell)
#
# 适用场景:
#   - 老版本(v1)已部署在 D:\GymProject + D:\gym-data
#   - 已从 GitHub 下载 v2 的 ZIP 文件 (GymProject-v2.zip)
#   - 想完整替换为 v2，保留数据库、上传文件、用户配置
#
# 用法:
#   1. 关闭运行中的 uvicorn 窗口 (Ctrl+C)
#   2. 以管理员身份打开 PowerShell:
#        cd D:\GymProject\deploy\windows
#        powershell -ExecutionPolicy Bypass -File replace_to_v2.ps1 -ZipPath "$HOME\Downloads\GymProject-v2.zip"
#   3. 按提示填写 DeepSeek API Key (可留空)
#
# 该脚本会:
#   - 备份 D:\GymProject\backend\.env
#   - 把旧 D:\GymProject 重命名为 D:\GymProject_old_v1 (失败可回滚)
#   - 解压新版到 D:\GymProject
#   - 复用旧 venv 和 node_modules (避免重新装包)
#   - 还原 .env 并追加 DEEPSEEK_* 配置
#   - 装新依赖 openai==1.55.0
#   - 重新 npm run build 前端
#   - 不动 D:\gym-data, 不动 MySQL, 不动 Nginx 配置

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, HelpMessage = "v2 ZIP 文件路径，例如 C:\Users\Admin\Downloads\GymProject-v2.zip")]
    [string]$ZipPath,

    [string]$ProjectRoot = "D:\GymProject",
    [string]$BackupRoot = "D:\GymProject_old_v1",
    [string]$DataDir = "D:\gym-data",
    [string]$NginxDir = "C:\nginx",
    [switch]$SkipBuild,
    [switch]$NonInteractive
)

$ErrorActionPreference = "Stop"

function Step($n, $title) {
    Write-Host ""
    Write-Host "===== [$n] $title =====" -ForegroundColor Cyan
}

function OkLog($msg) { Write-Host "  [OK] $msg" -ForegroundColor Green }
function WarnLog($msg) { Write-Host "  [WARN] $msg" -ForegroundColor Yellow }
function ErrLog($msg) { Write-Host "  [ERR] $msg" -ForegroundColor Red }

# -------- 0. 前置检查 --------
Step 0 "前置检查"

if (-not (Test-Path $ZipPath)) { ErrLog "ZIP 文件不存在: $ZipPath"; exit 1 }
OkLog "ZIP 文件存在: $ZipPath"

if (-not (Test-Path $ProjectRoot)) {
    ErrLog "未找到旧项目目录 $ProjectRoot，本脚本仅用于已部署机器升级。"
    ErrLog "若是首次部署请按 deploy\windows\README.md 走完整流程。"
    exit 1
}
OkLog "旧项目目录存在: $ProjectRoot"

if (-not (Test-Path $DataDir)) {
    WarnLog "未发现 $DataDir，运行时数据可能会丢失，建议确认后再继续。"
}
else {
    OkLog "数据目录独立存在: $DataDir (脚本不会动它)"
}

if (Test-Path $BackupRoot) {
    ErrLog "备份目录 $BackupRoot 已存在，请先手动处理 (重命名或删除) 后再运行本脚本。"
    exit 1
}

# 提示停止 uvicorn
Step 1 "请确认已停止 uvicorn 进程"
$running = Get-Process -Name "python","uvicorn" -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($ProjectRoot) }
if ($running) {
    WarnLog "检测到可能仍在运行的后端进程 (PID: $($running.Id -join ', '))"
    if (-not $NonInteractive) {
        $ans = Read-Host "继续执行将停止 nginx 但不会强杀后端，是否继续? (y/N)"
        if ($ans -ne "y") { Write-Host "已取消"; exit 0 }
    }
}
else {
    OkLog "未检测到来自 $ProjectRoot 的后端进程"
}

# 停 nginx
Step 2 "停止 Nginx"
if (Test-Path "$NginxDir\nginx.exe") {
    Push-Location $NginxDir
    try {
        & .\nginx.exe -s stop 2>$null
        Start-Sleep -Seconds 1
        OkLog "nginx 已停止 (如未运行会被忽略)"
    } catch {
        WarnLog "nginx 停止命令报错，可能本来就没运行"
    } finally {
        Pop-Location
    }
}
else {
    WarnLog "未找到 $NginxDir\nginx.exe，跳过"
}

# -------- 3. 备份 .env --------
Step 3 "备份关键文件"
$EnvFile = Join-Path $ProjectRoot "backend\.env"
$EnvBackup = "D:\env_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').txt"
if (Test-Path $EnvFile) {
    Copy-Item $EnvFile $EnvBackup -Force
    OkLog ".env 已备份到: $EnvBackup"
}
else {
    WarnLog "未找到 $EnvFile，跳过备份"
    $EnvBackup = $null
}

# -------- 4. 重命名旧目录 --------
Step 4 "重命名旧目录"
Rename-Item $ProjectRoot $BackupRoot
OkLog "$ProjectRoot -> $BackupRoot"

# -------- 5. 解压 v2 ZIP --------
Step 5 "解压 v2 ZIP"
$ExtractTmp = "D:\_gymproj_extract_$(Get-Random)"
try {
    Expand-Archive -Path $ZipPath -DestinationPath $ExtractTmp -Force
    $sub = Get-ChildItem $ExtractTmp -Directory | Select-Object -First 1
    if (-not $sub) { throw "ZIP 内容结构异常，没有顶层目录" }
    Move-Item $sub.FullName $ProjectRoot
    OkLog "已解压并移动到: $ProjectRoot"
}
finally {
    if (Test-Path $ExtractTmp) { Remove-Item $ExtractTmp -Recurse -Force -ErrorAction SilentlyContinue }
}

# 关键文件存在性检查
$CriticalFiles = @(
    "$ProjectRoot\backend\app\main.py",
    "$ProjectRoot\frontend\package.json",
    "$ProjectRoot\ai\checkpoints\stgcn.onnx"
)
$missing = $CriticalFiles | Where-Object { -not (Test-Path $_) }
if ($missing) {
    ErrLog "关键文件缺失，可能 ZIP 损坏或不是 v2 版本:"
    $missing | ForEach-Object { ErrLog "  - $_" }
    ErrLog "正在自动回滚..."
    Remove-Item $ProjectRoot -Recurse -Force -ErrorAction SilentlyContinue
    Rename-Item $BackupRoot $ProjectRoot
    ErrLog "已回滚到旧版本，请检查 ZIP 后重试"
    exit 1
}
OkLog "关键文件检查通过 (含 ai\checkpoints\stgcn.onnx)"

# -------- 6. 复用旧 venv 和 node_modules --------
Step 6 "复用旧虚拟环境和 node_modules"
$OldVenv = Join-Path $BackupRoot "backend\venv"
$NewVenv = Join-Path $ProjectRoot "backend\venv"
if (Test-Path $OldVenv) {
    Move-Item $OldVenv $NewVenv
    OkLog "venv 已迁移"
}
else {
    WarnLog "旧 venv 不存在，需要稍后手动 python -m venv venv && pip install -r requirements.txt"
}

$OldNM = Join-Path $BackupRoot "frontend\node_modules"
$NewNM = Join-Path $ProjectRoot "frontend\node_modules"
if (Test-Path $OldNM) {
    Move-Item $OldNM $NewNM
    OkLog "node_modules 已迁移"
}
else {
    WarnLog "旧 node_modules 不存在，build 前需要先 npm install"
}

# -------- 7. 还原 .env + 追加 DeepSeek 配置 --------
Step 7 "还原 .env 并配置 DeepSeek"
if ($EnvBackup -and (Test-Path $EnvBackup)) {
    Copy-Item $EnvBackup $EnvFile -Force
    OkLog ".env 已还原"

    $envContent = Get-Content $EnvFile -Raw
    if ($envContent -notmatch "DEEPSEEK_API_KEY") {
        $deepseekKey = ""
        if (-not $NonInteractive) {
            Write-Host ""
            Write-Host "  请输入 DeepSeek API Key (可留空，回车跳过；获取地址 https://platform.deepseek.com/api_keys )" -ForegroundColor Yellow
            $deepseekKey = Read-Host "  DEEPSEEK_API_KEY"
        }

        $appendLines = @"

# DeepSeek LLM (AI 健身计划推荐) - v2 新增
DEEPSEEK_API_KEY=$deepseekKey
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
"@
        Add-Content -Path $EnvFile -Value $appendLines
        if ($deepseekKey) {
            OkLog "DEEPSEEK_API_KEY 已写入 (LLM 模式)"
        }
        else {
            OkLog "未填写 KEY，AI 推荐将走本地启发式回退 (功能可用)"
        }
    }
    else {
        OkLog ".env 中已有 DEEPSEEK 配置，未追加"
    }
}
else {
    WarnLog "无 .env 备份，请按 backend\.env.example 手动创建"
}

# -------- 8. 装新增 Python 依赖 --------
Step 8 "安装新增 Python 依赖 (openai==1.55.0)"
$VenvPy = Join-Path $ProjectRoot "backend\venv\Scripts\python.exe"
if (Test-Path $VenvPy) {
    & $VenvPy -m pip install --quiet openai==1.55.0 2>&1 | Out-Host
    if ($LASTEXITCODE -ne 0) {
        WarnLog "默认源安装失败，尝试清华镜像源..."
        & $VenvPy -m pip install --quiet openai==1.55.0 -i https://pypi.tuna.tsinghua.edu.cn/simple 2>&1 | Out-Host
    }
    if ($LASTEXITCODE -eq 0) {
        OkLog "openai==1.55.0 安装完成"
    }
    else {
        ErrLog "openai 安装失败，请稍后手动: pip install openai==1.55.0"
    }
}
else {
    WarnLog "未找到 venv，跳过 (请手动 pip install openai==1.55.0)"
}

# -------- 9. 重新 build 前端 --------
if (-not $SkipBuild) {
    Step 9 "重新构建前端 (npm run build)"
    Push-Location (Join-Path $ProjectRoot "frontend")
    try {
        if (-not (Test-Path "node_modules")) {
            Write-Host "  node_modules 不存在，先 npm install..." -ForegroundColor Yellow
            npm install 2>&1 | Out-Host
        }
        npm run build 2>&1 | Out-Host
        if ($LASTEXITCODE -eq 0) {
            OkLog "前端构建成功 -> $ProjectRoot\frontend\dist\"
        }
        else {
            ErrLog "前端构建失败，请手动 cd frontend; npm install; npm run build 排查"
        }
    }
    finally {
        Pop-Location
    }
}
else {
    Step 9 "跳过前端构建 (-SkipBuild)"
}

# -------- 10. 完成 --------
Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "  v2 升级流程已完成！" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "下一步：" -ForegroundColor Cyan
Write-Host "  1. 启动后端 (新开 PowerShell 窗口):"
Write-Host "       cd $ProjectRoot\backend"
Write-Host "       .\venv\Scripts\Activate.ps1"
Write-Host "       uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2"
Write-Host ""
Write-Host "  2. 启动 Nginx (再开 PowerShell 窗口):"
Write-Host "       cd $NginxDir"
Write-Host "       .\nginx.exe"
Write-Host ""
Write-Host "  3. 浏览器访问 http://localhost:6006 验证:"
Write-Host "     - 实时分析 → 停止后应自动落库"
Write-Host "     - 左侧菜单「AI 健身计划」可生成计划"
Write-Host ""
Write-Host "如出现问题需要回滚:" -ForegroundColor Yellow
Write-Host "  Rename-Item $ProjectRoot ${ProjectRoot}_v2_failed"
Write-Host "  Rename-Item $BackupRoot $ProjectRoot"
Write-Host "  然后重启服务即可恢复 v1。"
Write-Host ""
Write-Host ".env 备份文件保留在: $EnvBackup" -ForegroundColor Gray
