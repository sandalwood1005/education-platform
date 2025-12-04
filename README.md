# 系统要求
操作系统:Ubuntu 20.04+/CentOS 8+/macOS

Python:3.12+

硬件要求
内存: 8GB+ (推荐16GB)

存储: 100GB+ (有视频存储需求时，推荐这个存储数，如果仅仅是为了学习，多少存储都可以)

| 服务 | 版本 | 端口 | 用途|
|:-------:|:--------:|:-------:|:-------:|
| MySQL | 8.0+ | 3306 | 主数据库 |
| Redis |	7.0+ | 6379 |	缓存和消息队列 |
| MinIO |	最新 | 9000 |	文件存储 |
| Elasticsearch |	8.x |	9200 | 搜索服务 |  

# 📥 快速开始

## 1. 克隆项目
``` bash
git clone https://github.com/sandlewood/education-platform.git
cd education-platform
```
## 2. 环境配置
```bash
# 复制环境配置模板
cp .env.example .env

# 编辑环境配置
vim .env
环境变量配置 (.env):

# 应用配置
FLASK_ENV=development
SECRET_KEY=your-super-secret-key-change-in-production
JWT_SECRET_KEY=your-jwt-secret-key-change-in-production

# 数据库配置
SQLALCHEMY_DATABASE_URL=mysql+pymysql://username:password@localhost/education_platform

# Redis配置
REDIS_URL=redis://localhost:6379/0

# MinIO配置
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
BUCKET_NAME=education-platform
MINIO_SECURE=False

# Elasticsearch配置
ELASTICSEARCH_URL=http://localhost:9200
```
## 3. 使用Docker快速部署（推荐）
### docker-compose.yml:
```yaml
version: '3.8'

services:
  # MySQL数据库
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpassword
      MYSQL_DATABASE: education_platform
      MYSQL_USER: platform_user
      MYSQL_PASSWORD: userpassword
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
    command: --default-authentication-plugin=mysql_native_password

  # Redis缓存和消息队列
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  # MinIO对象存储
  minio:
    image: minio/minio
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"

  # Elasticsearch搜索
  elasticsearch:
    image: elasticsearch:8.11.0
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    ports:
      - "9200:9200"
    volumes:
      - es_data:/usr/share/elasticsearch/data

  # 主应用服务
  web:
    build: .
    ports:
      - "5000:5000"
    environment:
      - FLASK_ENV=production
    depends_on:
      - mysql
      - redis
      - minio
      - elasticsearch
    volumes:
      - ./uploads:/app/uploads
    command: >
      sh -c "sleep 10 &&
             flask db upgrade &&
             python run.py"

  # Celery异步任务 worker
  celery-worker:
    build: .
    depends_on:
      - redis
      - mysql
      - minio
    command: celery -A app.celery_app worker --loglevel=info -E
    environment:
      - FLASK_ENV=production
    volumes:
      - ./uploads:/app/uploads

  # Celery Beat 定时任务
  celery-beat:
    build: .
    depends_on:
      - redis
      - mysql
    command: celery -A app.celery_app beat --loglevel=info
    environment:
      - FLASK_ENV=production

volumes:
  mysql_data:
  redis_data:
  minio_data:
  es_data:
```
### 启动所有服务:
```bash
# 构建并启动所有服务
docker-compose up -d --build

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f web
```
## 4. 手动安装部署
### 安装Python依赖:
```bash
pip install -e .
```
### 数据库初始化:
```bash
# 创建数据库
flask db init
flask db migrate -m "初始迁移"
flask db upgrade

# 创建默认角色和权限
flask shell
>>> from app import create_default_roles
>>> create_default_roles()
```
### 启动服务:
```bash
# 开发环境
python run.py

# 生产环境 (使用Gunicorn)
gunicorn -w 4 -b 0.0.0.0:5000 --access-logfile - run:app

# 启动Celery Worker (新终端)
celery -A app.celery_app worker --loglevel=info

# 启动Celery Beat (新终端)
celery -A app.celery_app beat --loglevel=info
```


# 🔧 生产环境配置
## Nginx配置
```nginx
# /etc/nginx/sites-available/education-platform
upstream education_app {
    server 127.0.0.1:5000;
}

server {
    listen 80;
    server_name your-domain.com;
    
    # 静态文件
    location /static {
        alias /path/to/your/app/static;
        expires 30d;
    }
    
    # API请求
    location /api {
        proxy_pass http://education_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
    
    # WebSocket支持
    location /socket.io {
        proxy_pass http://education_app;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```
## 系统服务配置
### systemd服务文件 (/etc/systemd/system/education-platform.service):
```ini
[Unit]
Description=Education Platform Web Service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/your/app
Environment=FLASK_ENV=production
ExecStart=/usr/local/bin/gunicorn -w 4 -b 0.0.0.0:5000 --access-logfile - run:app
Restart=always

[Install]
WantedBy=multi-user.target
```
# 📊 监控和维护
## 健康检查
```bash
# 应用健康检查
curl http://localhost:5000/api/monitor/system_status

# 数据库连接检查
flask shell
>>> from app import db
>>> db.session.execute('SELECT 1').fetchall()
```
## 备份策略
```bash
#!/bin/bash
# backup.sh

# 数据库备份
mysqldump -u username -p education_platform > backup/$(date +%Y%m%d)_mysql.sql

# MinIO数据备份
mc mirror minio/education-platform backup/minio/
```
