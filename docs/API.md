# API 接口文档

硕士论文辅导系统后端 API 接口说明。所有接口返回 JSON 格式数据。

## 基础信息

- **基础路径**: `http://{host}:{port}`
- **默认端口**: 8080
- **数据格式**: JSON (Content-Type: application/json)
- **文件上传**: multipart/form-data
- **跨域**: 支持 CORS (Access-Control-Allow-Origin: *)

## 通用响应格式

### 成功响应

```json
{
  "key": "value"
}
```

### 错误响应

```json
{
  "error": "错误描述信息"
}
```

### HTTP 状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 401 | 认证失败 |
| 404 | 资源不存在 |
| 409 | 资源冲突(如邮箱已注册) |

---

## 导师相关接口

### POST /api/advisor/register

导师注册账号。

**请求体:**

```json
{
  "name": "张教授",
  "email": "zhang@university.edu.cn",
  "password": "secure123"
}
```

**成功响应 (201):**

```json
{
  "id": 1,
  "name": "张教授",
  "email": "zhang@university.edu.cn"
}
```

**错误响应:**

| 状态码 | 场景 |
|--------|------|
| 400 | 缺少必填字段 (name/email/password) |
| 409 | 邮箱已被注册 |

**curl 示例:**

```bash
curl -X POST http://localhost:8080/api/advisor/register \
  -H "Content-Type: application/json" \
  -d '{"name":"张教授","email":"zhang@university.edu.cn","password":"secure123"}'
```

---

### POST /api/advisor/login

导师登录。

**请求体:**

```json
{
  "email": "zhang@university.edu.cn",
  "password": "secure123"
}
```

**成功响应 (200):**

```json
{
  "token": "uuid-token-string",
  "advisor": {
    "id": 1,
    "name": "张教授",
    "email": "zhang@university.edu.cn"
  }
}
```

**错误响应:**

| 状态码 | 场景 |
|--------|------|
| 400 | 缺少 email 或 password |
| 401 | 邮箱或密码错误 |

**curl 示例:**

```bash
curl -X POST http://localhost:8080/api/advisor/login \
  -H "Content-Type: application/json" \
  -d '{"email":"zhang@university.edu.cn","password":"secure123"}'
```

---

## 学生管理接口

### GET /api/students

获取导师名下学生列表。

**查询参数:**

| 参数 | 类型 | 必须 | 说明 |
|------|------|------|------|
| advisor_id | integer | 是 | 导师 ID |

**成功响应 (200):**

```json
{
  "students": [
    {
      "id": 1,
      "name": "李同学",
      "email": "li@student.edu.cn",
      "advisor_id": 1,
      "created_at": "2024-01-15 10:30:00"
    }
  ]
}
```

**curl 示例:**

```bash
curl http://localhost:8080/api/students?advisor_id=1
```

---

### POST /api/students

添加学生。

**请求体:**

```json
{
  "name": "李同学",
  "email": "li@student.edu.cn",
  "advisor_id": 1
}
```

**成功响应 (201):**

```json
{
  "id": 1,
  "name": "李同学",
  "email": "li@student.edu.cn"
}
```

**错误响应:**

| 状态码 | 场景 |
|--------|------|
| 400 | 缺少必填字段 (name/email/advisor_id) |

**curl 示例:**

```bash
curl -X POST http://localhost:8080/api/students \
  -H "Content-Type: application/json" \
  -d '{"name":"李同学","email":"li@student.edu.cn","advisor_id":1}'
```

---

## 标准文档接口

### GET /api/standards

获取导师上传的标准文档列表。

**查询参数:**

| 参数 | 类型 | 必须 | 说明 |
|------|------|------|------|
| advisor_id | integer | 是 | 导师 ID |

**成功响应 (200):**

```json
{
  "standards": [
    {
      "id": 1,
      "advisor_id": 1,
      "title": "硕士论文格式规范2024",
      "filename": "format_standard.pdf",
      "content": "提取的文本内容...",
      "uploaded_at": "2024-01-15 11:00:00"
    }
  ]
}
```

**curl 示例:**

```bash
curl http://localhost:8080/api/standards?advisor_id=1
```

---

### POST /api/standards/upload

上传标准文档(multipart/form-data)。

**请求字段:**

| 字段 | 类型 | 必须 | 说明 |
|------|------|------|------|
| advisor_id | string | 是 | 导师 ID |
| title | string | 是 | 文档标题 |
| file | file | 是 | 标准文档文件 (PDF) |

**成功响应 (201):**

```json
{
  "id": 1,
  "title": "硕士论文格式规范2024",
  "filename": "format_standard.pdf"
}
```

**错误响应:**

| 状态码 | 场景 |
|--------|------|
| 400 | 缺少 advisor_id、title 或文件 |

**curl 示例:**

```bash
curl -X POST http://localhost:8080/api/standards/upload \
  -F "advisor_id=1" \
  -F "title=硕士论文格式规范2024" \
  -F "file=@format_standard.pdf"
```

---

## 论文提交接口

### GET /api/submissions

获取论文提交列表。支持按导师或学生筛选。

**查询参数(二选一):**

| 参数 | 类型 | 说明 |
|------|------|------|
| advisor_id | integer | 导师 ID(获取其所有学生的提交) |
| student_id | integer | 学生 ID(获取该学生的提交) |

**成功响应 (200):**

```json
{
  "submissions": [
    {
      "id": 1,
      "student_id": 1,
      "standard_id": 1,
      "filename": "thesis_v1.pdf",
      "filepath": "server/uploads/uuid_thesis_v1.pdf",
      "version": 1,
      "status": "pending",
      "submitted_at": "2024-01-20 14:00:00"
    }
  ]
}
```

**提交状态说明:**

| 状态 | 说明 |
|------|------|
| pending | 待审阅 |
| needs_revision | 需要修改 |
| passed | 自动审阅通过 |
| approved | 导师审批通过 |

**curl 示例:**

```bash
curl http://localhost:8080/api/submissions?advisor_id=1
curl http://localhost:8080/api/submissions?student_id=1
```

---

### POST /api/submissions/upload

学生提交论文(multipart/form-data)。自动递增版本号。

**请求字段:**

| 字段 | 类型 | 必须 | 说明 |
|------|------|------|------|
| student_id | string | 是 | 学生 ID |
| standard_id | string | 是 | 对应标准文档 ID |
| file | file | 是 | 论文 PDF 文件 |

**成功响应 (201):**

```json
{
  "id": 2,
  "filename": "thesis_v2.pdf",
  "version": 2,
  "status": "pending"
}
```

**curl 示例:**

```bash
curl -X POST http://localhost:8080/api/submissions/upload \
  -F "student_id=1" \
  -F "standard_id=1" \
  -F "file=@thesis.pdf"
```

---

### POST /api/submissions/{id}/analyze

触发对指定论文的 LLM 分析。系统将论文内容与标准对比,识别问题并生成审阅结果。若发现问题超过阈值,自动邮件通知学生。

**路径参数:**

| 参数 | 说明 |
|------|------|
| id | 提交 ID |

**成功响应 (200):**

```json
{
  "review_id": 1,
  "status": "needs_revision",
  "issue_count": 5,
  "issues": [
    {
      "page": 3,
      "category": "format",
      "description": "标题字号应为三号黑体,当前使用的字号偏小",
      "suggestion": "将第三页标题字号调整为三号黑体",
      "severity": "medium"
    },
    {
      "page": 7,
      "category": "citation",
      "description": "参考文献格式不符合 GB/T 7714 标准",
      "suggestion": "按照 GB/T 7714-2015 标准重新格式化参考文献",
      "severity": "high"
    }
  ],
  "summary": "论文格式存在若干问题,需要修改后重新提交。",
  "passed": false
}
```

**问题分类 (category):**

| 分类 | 说明 |
|------|------|
| format | 格式问题(字体、字号、间距等) |
| structure | 结构问题(章节缺失、顺序不当) |
| content | 内容问题(论述不充分等) |
| citation | 引用问题(格式、缺失引用) |
| language | 语言问题(语法、表达) |

**严重程度 (severity):**

| 等级 | 说明 |
|------|------|
| high | 高 - 必须修改 |
| medium | 中 - 建议修改 |
| low | 低 - 可选修改 |

**curl 示例:**

```bash
curl -X POST http://localhost:8080/api/submissions/1/analyze
```

---

### GET /api/submissions/{id}/reviews

获取指定论文的全部审阅历史记录。

**路径参数:**

| 参数 | 说明 |
|------|------|
| id | 提交 ID |

**成功响应 (200):**

```json
{
  "reviews": [
    {
      "id": 1,
      "submission_id": 1,
      "issues": [
        {
          "page": 3,
          "category": "format",
          "description": "标题字号不符合要求",
          "suggestion": "调整为三号黑体",
          "severity": "medium"
        }
      ],
      "issue_count": 1,
      "status": "needs_revision",
      "reviewed_at": "2024-01-20 15:00:00"
    }
  ]
}
```

**curl 示例:**

```bash
curl http://localhost:8080/api/submissions/1/reviews
```

---

### POST /api/submissions/{id}/approve

导师手动审批通过论文。通过后系统将论文 PDF 通过邮件发送给导师进行创新性评审。

**路径参数:**

| 参数 | 说明 |
|------|------|
| id | 提交 ID |

**成功响应 (200):**

```json
{
  "status": "approved",
  "message": "Submission approved and sent to advisor"
}
```

**错误响应:**

| 状态码 | 场景 |
|--------|------|
| 404 | 提交不存在 |

**curl 示例:**

```bash
curl -X POST http://localhost:8080/api/submissions/1/approve
```

---

## 数据库模型

### advisors (导师)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键,自增 |
| name | TEXT | 姓名 |
| email | TEXT | 邮箱(唯一) |
| password_hash | TEXT | 密码哈希 |
| created_at | TEXT | 创建时间 |

### students (学生)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键,自增 |
| name | TEXT | 姓名 |
| email | TEXT | 邮箱 |
| advisor_id | INTEGER | 所属导师 ID (外键) |
| created_at | TEXT | 创建时间 |

### standards (标准文档)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键,自增 |
| advisor_id | INTEGER | 所属导师 ID (外键) |
| title | TEXT | 文档标题 |
| filename | TEXT | 原始文件名 |
| content | TEXT | 提取的文本内容 |
| uploaded_at | TEXT | 上传时间 |

### submissions (论文提交)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键,自增 |
| student_id | INTEGER | 学生 ID (外键) |
| standard_id | INTEGER | 对应标准 ID (外键) |
| filename | TEXT | 原始文件名 |
| filepath | TEXT | 服务器存储路径 |
| version | INTEGER | 版本号(默认 1) |
| status | TEXT | 状态(默认 pending) |
| submitted_at | TEXT | 提交时间 |

### reviews (审阅记录)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键,自增 |
| submission_id | INTEGER | 对应提交 ID (外键) |
| issues | TEXT | 问题列表 (JSON 字符串) |
| issue_count | INTEGER | 问题数量 |
| status | TEXT | 审阅结果状态 |
| reviewed_at | TEXT | 审阅时间 |
