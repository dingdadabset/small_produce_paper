# 硕士论文辅导系统

基于微信小程序的硕士论文自动审阅与辅导系统。导师可通过小程序管理学生、上传论文格式标准,系统利用大语言模型(LLM)自动对比学生提交的论文与标准要求,逐页识别问题并通过邮件通知学生修改,直至论文达标后提交导师进行创新性评审。

## 系统概述

### 核心功能

- **导师管理**: 导师注册/登录,管理名下学生
- **标准上传**: 导师上传论文格式规范文档,系统提取文本内容
- **论文提交**: 学生通过小程序或分享链接提交论文 PDF
- **自动审阅**: 系统调用 LLM 将论文与标准逐页对比,识别格式、结构、内容、引用、语言等问题
- **邮件通知**: 审阅发现问题时自动邮件通知学生,附带修改建议
- **版本追踪**: 支持学生多次修改提交,自动递增版本号
- **终审流转**: 论文通过自动审阅后,系统邮件发送给导师进行创新性评审

### 工作流程

```
导师注册/登录
    │
    ├── 添加学生(姓名、邮箱)
    ├── 上传格式标准文档
    │
    ▼
学生提交论文 PDF
    │
    ▼
系统自动分析(LLM 对比标准)
    │
    ├── 问题数 >= 阈值 ──→ 邮件通知学生修改 ──→ 学生重新提交(版本+1)
    │                                              │
    │                                              ▼
    │                                         再次分析(循环)
    │
    ├── 问题数 < 阈值 ──→ 标记通过
    │
    ▼
导师审批 ──→ 邮件发送论文给导师进行创新性评审
```

## 技术架构

```
┌──────────────────────────────────────────────────────┐
│                  微信小程序前端                        │
│  (WXML + WXSS + JavaScript)                          │
│  pages: login, index, students, standards,           │
│         submissions, submission-detail,              │
│         student-submit, profile                      │
└────────────────────────┬─────────────────────────────┘
                         │ HTTP JSON API
                         ▼
┌──────────────────────────────────────────────────────┐
│                Python 后端服务                         │
│  (http.server + ThreadingHTTPServer)                 │
│                                                      │
│  ┌─────────┐ ┌──────────┐ ┌───────────────┐        │
│  │ API路由  │ │ PDF解析器 │ │ LLM分析引擎   │        │
│  └─────────┘ └──────────┘ └───────────────┘        │
│  ┌─────────┐ ┌──────────┐                           │
│  │数据库层  │ │ 邮件服务  │                           │
│  └─────────┘ └──────────┘                           │
└────────────────────────┬─────────────────────────────┘
                         │
              ┌──────────┼──────────┐
              ▼          ▼          ▼
         SQLite DB   LLM API    SMTP Server
```

### 技术栈

| 组件 | 技术 |
|------|------|
| 前端 | 微信小程序 (WXML/WXSS/JS) |
| 后端 | Python 3.11 标准库 (http.server, sqlite3, smtplib, urllib.request) |
| 数据库 | SQLite |
| 论文分析 | 大语言模型 API (兼容 OpenAI 接口) |
| 邮件通知 | SMTP |

## 项目结构

```
├── miniprogram/                  # 微信小程序前端
│   ├── app.js                    # 小程序入口
│   ├── app.json                  # 全局配置
│   ├── app.wxss                  # 全局样式
│   ├── project.config.json       # 开发工具项目配置
│   ├── sitemap.json              # 站点地图
│   ├── utils/
│   │   └── request.js            # HTTP 请求封装
│   └── pages/
│       ├── login/                # 登录页
│       ├── index/                # 导师首页/仪表盘
│       ├── students/             # 学生管理
│       ├── standards/            # 标准文档管理
│       ├── submissions/          # 论文提交列表
│       ├── submission-detail/    # 提交详情/审阅结果
│       ├── student-submit/       # 学生提交页(分享入口)
│       └── profile/              # 个人中心/设置
├── server/                       # Python 后端
│   ├── main.py                   # 服务入口
│   ├── app/
│   │   ├── __init__.py
│   │   ├── api.py                # API 路由处理器
│   │   ├── database.py           # 数据库层 (SQLite)
│   │   ├── analyzer.py           # LLM 论文分析引擎
│   │   ├── email_service.py      # 邮件通知服务
│   │   ├── pdf_parser.py         # PDF 文本提取
│   │   ├── config.py             # 配置管理
│   │   └── utils.py              # 工具函数
│   ├── data/                     # 数据库文件目录
│   └── uploads/                  # 上传文件存储
├── tests/                        # 后端测试
│   ├── conftest.py               # pytest 配置与 fixtures
│   ├── test_api.py
│   ├── test_analyzer.py
│   ├── test_database.py
│   ├── test_email_service.py
│   └── test_pdf_parser.py
└── docs/                         # 项目文档
    ├── API.md                    # API 接口文档
    └── DEPLOYMENT.md             # 部署指南
```

## 快速开始

### 环境要求

- Python 3.11+
- 微信开发者工具 (前端开发/调试)

### 后端启动

1. 配置环境变量:

```bash
# LLM API 配置(必须)
export LLM_API_KEY="your-api-key"
export LLM_API_URL="https://api.openai.com/v1/chat/completions"
export LLM_MODEL="gpt-4"

# 邮件服务配置(必须)
export SMTP_HOST="smtp.example.com"
export SMTP_PORT="587"
export SMTP_USER="your-email@example.com"
export SMTP_PASSWORD="your-password"
export SMTP_FROM="your-email@example.com"
```

2. 启动服务:

```bash
python server/main.py --port 8080
```

服务启动后监听 `http://0.0.0.0:8080`。

### 前端配置

1. 使用微信开发者工具导入 `miniprogram/` 目录
2. 在 `miniprogram/project.config.json` 中填入你的小程序 AppID
3. 修改 `miniprogram/app.js` 中的 `baseUrl` 为你的后端服务地址:

```javascript
globalData: {
  baseUrl: 'https://your-server-domain.com'
}
```

4. 编译并预览

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `LLM_API_KEY` | 大语言模型 API 密钥 | (空) |
| `LLM_API_URL` | LLM API 接口地址 | `https://api.openai.com/v1/chat/completions` |
| `LLM_MODEL` | 使用的模型名称 | `gpt-4` |
| `SMTP_HOST` | SMTP 服务器地址 | (空) |
| `SMTP_PORT` | SMTP 服务器端口 | `587` |
| `SMTP_USER` | SMTP 认证用户名 | (空) |
| `SMTP_PASSWORD` | SMTP 认证密码 | (空) |
| `SMTP_FROM` | 发件人邮箱地址 | (空) |
| `DATABASE_PATH` | SQLite 数据库路径 | `server/data/thesis.db` |
| `UPLOAD_DIR` | 文件上传存储目录 | `server/uploads` |
| `SERVER_HOST` | 服务监听地址 | `0.0.0.0` |
| `SERVER_PORT` | 服务监听端口 | `8080` |
| `PASS_THRESHOLD` | 通过阈值(问题数低于此值即通过) | `3` |

## API 接口概览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/advisor/register` | 导师注册 |
| POST | `/api/advisor/login` | 导师登录 |
| GET | `/api/students?advisor_id=X` | 获取学生列表 |
| POST | `/api/students` | 添加学生 |
| POST | `/api/standards/upload` | 上传标准文档 (multipart) |
| GET | `/api/standards?advisor_id=X` | 获取标准列表 |
| POST | `/api/submissions/upload` | 提交论文 (multipart) |
| GET | `/api/submissions?advisor_id=X` | 获取提交列表 |
| POST | `/api/submissions/{id}/analyze` | 触发论文分析 |
| GET | `/api/submissions/{id}/reviews` | 获取审阅记录 |
| POST | `/api/submissions/{id}/approve` | 审批通过 |

详细接口文档请参阅 [docs/API.md](docs/API.md)。

## 开发与测试

### 运行测试

```bash
python -m pytest tests/ -v
```

当前测试覆盖 56 个测试用例,涵盖数据库操作、API 路由、PDF 解析、LLM 分析器、邮件服务等模块。

### 无 LLM API Key 的开发模式

当未配置 `LLM_API_KEY` 环境变量时,系统自动使用 `MockAnalyzer` 返回模拟分析结果,方便本地开发调试。

## 配置说明

### SMTP 邮件配置

系统通过 SMTP 发送两类邮件:
1. **修改通知**: 论文分析发现问题时,发送给学生,包含逐条修改建议
2. **终审通知**: 论文通过自动审阅后,发送给导师,附带论文 PDF 附件

常用邮件服务配置示例:

```bash
# QQ 邮箱
export SMTP_HOST="smtp.qq.com"
export SMTP_PORT="587"

# 163 邮箱
export SMTP_HOST="smtp.163.com"
export SMTP_PORT="25"

# Gmail
export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
```

### LLM API 配置

系统兼容 OpenAI 接口格式的 LLM 服务。可使用:
- OpenAI API
- Azure OpenAI
- 国内兼容接口(如通义千问、智谱等提供的 OpenAI 兼容模式)

## 许可证

本项目仅供学术研究与教学辅助使用。
