# ViNote 部署与运行指南

本文档说明如何从此源码包部署和运行 ViNote。

---

## 目录结构

```
ViNote-release/
├── backend/              # Python 后端 (FastAPI)
│   ├── main.py           # 应用入口
│   ├── config/           # 配置模块
│   ├── core/             # 核心模块 (AI客户端、中间件、生命Maintainer期)
│   ├── routers/          # API 路由
│   ├── services/         # 业务服务 (转录、笔记、问答等)
│   ├── utils/            # 工具函数
│   └── anp/              # ANP 协议模块 (可选)
├── web/                  # React 前端 (Vite + TypeScript)
│   ├── src/              # 前端源码
│   ├── public/           # 静态资源
│   ├── package.json      # 前端依赖
│   └── vite.config.ts    # Vite 配置
├── pyproject.toml        # Python 项目配置与依赖
├── Dockerfile            # Docker 镜像构建
├── docker-compose.yml    # Docker Compose 编排
├── start.sh              # Linux/macOS 一键启动脚本
├── start.bat             # Windows 一键启动脚本
├── .env.example          # 环境变量模板
├── cookies.txt.example   # B站 Cookies 格式示例
└── README.md             # 项目介绍
```

---

## 前置要求

| 依赖 | 版本要求 | 用途 | 安装方式 |
|------|---------|------|---------|
| Python | 3.10+ | 后端运行 | [python.org](https://www.python.org/downloads/) |
| FFmpeg | 任意新版 | 音视频处理 | `brew install ffmpeg` / `apt install ffmpeg` |
| Node.js | 18+ | 前端构建 | [nodejs.org](https://nodejs.org/) |
| uv (推荐) | 最新 | Python 包管理 | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

---

## 方式一：一键启动（推荐）

### macOS / Linux

```bash
cd ViNote-release

# 1. 配置环境变量（首次运行）
cp .env.example .env
# 编辑 .env，至少填写以下三项：
#   REDACTED_CREDENTIAL_NAME=your-api-key
#   OPENAI_BASE_URL=https://api.openai.com/v1
#   OPENAI_MODEL=gpt-4o

# 2. 一键启动
chmod +x start.sh
./start.sh
```

### Windows

```cmd
cd ViNote-release

:: 1. 配置环境变量（首次运行）
copy .env.example .env
:: 编辑 .env，填写 REDACTED_CREDENTIAL_NAME 等

:: 2. 一键启动
start.bat
```

脚本会自动完成以下步骤：
- 检查 Python、FFmpeg、Node.js
- 安装后端 Python 依赖
- 构建前端到 `static-build/`
- 释放被占用的端口
- 启动 ViNote 服务（默认端口 8999）
- 显示局域网访问地址

---

## 方式二：手动启动

### 步骤 1：安装后端依赖

```bash
cd ViNote-release

# 使用 uv（推荐）
uv sync

# 或使用 pip
python3 -m pip install -e .
```

### 步骤 2：构建前端

```bash
cd web
npm install
npm run build
cd ..
```

构建产物输出到 `static-build/`，后端会自动托管。

### 步骤 3：配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，必须配置：

```ini
REDACTED_CREDENTIAL_NAME=your-api-key-here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o
```

### 步骤 4：启动后端

```bash
# 使用 uv
uv run uvicorn backend.main:app --host 0.0.0.0 --port 8999

# 或使用 pip 安装后直接运行
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8999
```

### 步骤 5：访问应用

打开浏览器：http://localhost:8999

---

## 方式三：Docker 部署

```bash
cd ViNote-release

# 1. 配置环境变量
cp .env.example .env
# 编辑 .env

# 2. 构建并启动
docker compose up -d

# 3. 查看日志
docker compose logs -f

# 4. 停止
docker compose down
```

---

## 局域网部署

ViNote 默认绑定 `0.0.0.0`，天然支持局域网访问。启动后控制台会显示：

```
  ➜  本机访问:   http://localhost:8999
  ➜  局域网访问: http://192.168.x.x:8999
```

局域网内其他设备直接访问显示的局域网地址即可。

如需自定义端口，在 `.env` 中设置：

```ini
APP_PORT=9000
```

---

## 环境变量说明

| 变量 | 说明 | 默认值 | 必须 |
|------|------|--------|------|
| `REDACTED_CREDENTIAL_NAME` | LLM API 密钥 | - | 是 |
| `OPENAI_BASE_URL` | LLM API 地址 | `https://api.openai.com/v1` | 是 |
| `OPENAI_MODEL` | 使用的模型 | `gpt-4o` | 是 |
| `WHISPER_MODEL_SIZE` | Whisper 模型大小 | `base` | 否 |
| `ASR_PROVIDER` | 语音识别引擎 (`whisper`/`funasr`/`qwen3`) | `whisper` | 否 |
| `ASR_DEVICE` | 推理设备 (`cpu`/`cuda:0`/`mps`) | `cpu` | 否 |
| `APP_HOST` | 监听地址 | `0.0.0.0` | 否 |
| `APP_PORT` | 监听端口 | `8999` | 否 |
| `VIDEO_SEARCH_PROVIDERS` | 搜索源 (`local`/`anp`) | `local` | 否 |

完整配置参见 `.env.example`。

---

## B站 Cookies 配置（可选）

下载 B站视频需要登录凭证，否则可能报 412 错误。

```bash
# 方法 1：通过 yt-dlp 自动导出（推荐）
pip install yt-dlp
yt-dlp --cookies-from-browser chrome --cookies bilibili_cookies.txt https://www.bilibili.com

# 方法 2：手动配置
cp cookies.txt.example bilibili_cookies.txt
# 按文件中的格式说明填写
```

---

## 开发模式

如果需要前后端分离开发调试：

```bash
# 终端 1：启动后端（开发模式，支持热重载）
uv run uvicorn backend.main:app --reload --port 8999

# 终端 2：启动前端开发服务器
cd web
npm run dev
# 前端运行在 http://localhost:5173，自动代理 /api 到后端
```

---

## 常见问题

### Q: 启动后页面空白？
确保前端已构建。运行 `cd web && npm install && npm run build`，或使用 `start.sh` 自动处理。

### Q: 转录失败或速度很慢？
- 默认使用 `whisper base` 模型，首次运行会自动下载（约 150MB）
- 如有 GPU，在 `.env` 中设置 `ASR_DEVICE=cuda:0`（NVIDIA）或 `ASR_DEVICE=mps`（Apple Silicon）
- 可切换更小的模型：`WHISPER_MODEL_SIZE=tiny`

### Q: 端口被占用？
`start.sh` / `start.bat` 会自动释放端口。手动启动时可换端口：`--port 9000`

### Q: 兼容哪些 LLM？
任何兼容 OpenAI API 格式的服务均可，如 DeepSeek、通义千问等。修改 `.env` 中的 `OPENAI_BASE_URL` 和 `OPENAI_MODEL` 即可。
