# 部署指南

硕士论文辅导系统生产环境部署说明。

## 部署架构

```
用户微信客户端
    │
    ▼ (HTTPS)
Nginx 反向代理 (443)
    │
    ▼ (HTTP)
Python 后端服务 (8080)
    │
    ├── SQLite 数据库
    ├── 文件存储目录
    ├── LLM API (外部)
    └── SMTP 服务 (外部)
```

## 服务器要求

- 操作系统: Linux (推荐 Ubuntu 20.04+/CentOS 7+)
- Python: 3.11+
- 内存: 512MB+
- 磁盘: 根据论文存储量,建议 10GB+
- 网络: 需要访问 LLM API 和 SMTP 服务

## 后端部署

### 1. 准备服务器

```bash
# 创建应用目录
mkdir -p /opt/thesis-review
cd /opt/thesis-review

# 将项目文件上传至服务器
# 需要的目录: server/
```

### 2. 配置环境变量

创建环境变量配置文件:

```bash
cat > /opt/thesis-review/.env << 'EOF'
# LLM API 配置
LLM_API_KEY=your-api-key-here
LLM_API_URL=https://api.openai.com/v1/chat/completions
LLM_MODEL=gpt-4

# SMTP 邮件配置
SMTP_HOST=smtp.qq.com
SMTP_PORT=587
SMTP_USER=your-email@qq.com
SMTP_PASSWORD=your-smtp-password
SMTP_FROM=your-email@qq.com

# 服务配置
SERVER_HOST=0.0.0.0
SERVER_PORT=8080
DATABASE_PATH=/opt/thesis-review/data/thesis.db
UPLOAD_DIR=/opt/thesis-review/uploads

# 通过阈值
PASS_THRESHOLD=3
EOF
```

### 3. 创建数据目录

```bash
mkdir -p /opt/thesis-review/data
mkdir -p /opt/thesis-review/uploads
```

### 4. 使用 systemd 管理服务

创建 systemd 服务文件:

```bash
cat > /etc/systemd/system/thesis-review.service << 'EOF'
[Unit]
Description=Thesis Review System Backend
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/thesis-review
EnvironmentFile=/opt/thesis-review/.env
ExecStart=/usr/bin/python3 server/main.py --port 8080
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
```

启动服务:

```bash
# 设置目录权限
chown -R www-data:www-data /opt/thesis-review

# 启动并设置开机自启
systemctl daemon-reload
systemctl enable thesis-review
systemctl start thesis-review

# 查看状态
systemctl status thesis-review

# 查看日志
journalctl -u thesis-review -f
```

### 5. 配置 Nginx 反向代理

微信小程序要求后端接口必须使用 HTTPS,因此需要配置 Nginx 反向代理和 SSL 证书。

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    # SSL 证书配置
    ssl_certificate /etc/nginx/ssl/your-domain.crt;
    ssl_certificate_key /etc/nginx/ssl/your-domain.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # 文件上传大小限制(论文 PDF 可能较大)
    client_max_body_size 50m;

    location /api/ {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 超时设置(分析接口可能耗时较长)
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;
    }
}

# HTTP 重定向到 HTTPS
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}
```

启用配置:

```bash
# 测试配置
nginx -t

# 重新加载
systemctl reload nginx
```

### 6. SSL 证书

推荐使用 Let's Encrypt 免费证书:

```bash
# 安装 certbot
apt install certbot python3-certbot-nginx

# 自动获取并配置证书
certbot --nginx -d your-domain.com

# 证书自动续期(certbot 会自动配置 cron)
certbot renew --dry-run
```

## 微信小程序配置

### 1. 域名白名单

在微信公众平台小程序管理后台配置服务器域名:

1. 登录 [微信公众平台](https://mp.weixin.qq.com/)
2. 进入 "开发" -> "开发管理" -> "开发设置"
3. 在 "服务器域名" 中配置:
   - **request 合法域名**: `https://your-domain.com`
   - **uploadFile 合法域名**: `https://your-domain.com`

注意事项:
- 域名必须使用 HTTPS
- 域名必须已完成 ICP 备案
- 每月最多修改 5 次

### 2. 更新小程序代码

修改 `miniprogram/app.js` 中的服务器地址:

```javascript
globalData: {
  baseUrl: 'https://your-domain.com'
}
```

### 3. 发布小程序

1. 在微信开发者工具中上传代码
2. 在微信公众平台提交审核
3. 审核通过后发布

## 数据备份

### SQLite 数据库备份

```bash
# 创建备份脚本
cat > /opt/thesis-review/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/thesis-review/backups"
mkdir -p $BACKUP_DIR
DATE=$(date +%Y%m%d_%H%M%S)
cp /opt/thesis-review/data/thesis.db "$BACKUP_DIR/thesis_$DATE.db"
# 保留最近 30 天的备份
find $BACKUP_DIR -name "thesis_*.db" -mtime +30 -delete
EOF

chmod +x /opt/thesis-review/backup.sh

# 添加定时任务(每天凌晨 2 点备份)
echo "0 2 * * * /opt/thesis-review/backup.sh" | crontab -
```

### 上传文件备份

```bash
# 定期同步上传目录到备份位置
rsync -avz /opt/thesis-review/uploads/ /backup/thesis-uploads/
```

## 监控与维护

### 健康检查

```bash
# 简单的健康检查(检查服务是否响应)
curl -s http://localhost:8080/api/students?advisor_id=0
```

### 日志查看

```bash
# 查看服务日志
journalctl -u thesis-review -f

# 查看最近的错误
journalctl -u thesis-review --since "1 hour ago" -p err
```

### 常见问题

#### 1. 分析接口超时

LLM API 调用可能耗时较长,确保:
- Nginx proxy_read_timeout 设置足够大(建议 120s)
- LLM API 服务稳定可用

#### 2. 文件上传失败

检查:
- Nginx client_max_body_size 是否足够(建议 50m)
- 上传目录权限是否正确
- 磁盘空间是否充足

#### 3. 邮件发送失败

检查:
- SMTP 配置是否正确
- 邮箱是否开启了 SMTP 服务
- 对于 QQ/163 邮箱需要使用授权码而非登录密码

#### 4. 数据库锁定

SQLite 在高并发写入时可能出现锁定:
- 系统使用 ThreadingHTTPServer,每个请求在独立线程处理
- 数据库使用线程本地连接,减少锁冲突
- 如并发量较大,考虑迁移到 PostgreSQL/MySQL

## 安全建议

1. **不要将 .env 文件提交到版本控制**
2. **定期更新服务器系统补丁**
3. **限制服务器 SSH 访问(使用密钥登录)**
4. **配置防火墙仅开放 80/443 端口**
5. **定期备份数据库和上传文件**
6. **LLM API Key 和 SMTP 密码定期轮换**

## 扩展部署选项

### Docker 部署

如需容器化部署,可创建 Dockerfile:

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY server/ ./server/
RUN mkdir -p data uploads

EXPOSE 8080

CMD ["python", "server/main.py", "--port", "8080"]
```

构建并运行:

```bash
docker build -t thesis-review .
docker run -d \
  --name thesis-review \
  -p 8080:8080 \
  --env-file .env \
  -v /data/thesis:/app/data \
  -v /data/uploads:/app/uploads \
  thesis-review
```

### 多实例部署

如需更高可用性,可部署多个后端实例:
- 使用共享文件存储(NFS/对象存储)存放上传文件
- 将 SQLite 替换为 PostgreSQL/MySQL 支持多实例并发
- 使用 Nginx upstream 进行负载均衡
