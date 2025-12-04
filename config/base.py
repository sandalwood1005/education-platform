from datetime import timedelta
import os 
from dotenv import load_dotenv

load_dotenv()

class Config:
    """基础配置"""

    SECRET_KEY=os.environ.get('SECRET_KEY')
    SESSION_COOKIE_SECURE=True
    SESSION_COOKIE_HTTPONLY=True
    SESSION_COOKIE_SAMESITE='Lax'

    # MySQL数据库配置
    SQLALCHEMY_DATABASE_URI=os.environ.get('SQLALCHEMY_DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS=False
    SQLALCHEMY_ENGINE_OPTIONS={
        'pool_size':20, #表示最多可以同时建立多少个数据库连接
        'max_overflow':30, #表示在达到最大连接数（max_connections）后，允许额外创建的连接数量
        'pool_pre_ping':True, #用于控制连接池在每次从池中获取数据库连接之前是否先发送一个测试查询（通常是 `SELECT 1`）来检查连接是否仍然有效
        'pool_recycle':3600, #表示连接池中连接的最大空闲时间，超过这个时间后，连接会被回收
    }

    #JWT配置
    JWT_SECRET_KEY=os.environ.get('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=24)
    JWT_REFRESH_TOKEN_EXPIRES=timedelta(days=30)
    JWT_COOKIE_SECURE=True
    JWT_COOKIE_CSRF_PROTECT=True

    # Redis配置
    REDIS_URL=os.environ.get('REDIS_URL')

    # Minio配置
    MINIO_ENDPOINT=os.environ.get('MINIO_ENDPOINT')
    MINIO_ACCESS_KEY=os.environ.get('MINIO_ACCESS_KEY') # Minio的访问密钥,作为键值对里面的key
    MINIO_SECRET_KEY=os.environ.get('MINIO_SECRET_KEY') # Minio的密钥,作为键值对里面的value
    MINIO_SECURE=False # 是否使用SSL,用于指定 MinIO 服务是否使用安全连接（即 HTTPS）
    BUCKET_NAME=os.environ.get('BUCKET_NAME')

    # Elasticsearch配置
    ELASTICSEARCH_URL=os.environ.get('ELASTICSEARCH_URL')

    # celery配置
    CELERY_BROKER_URL=REDIS_URL
    CELERY_RESULT_BACKEND=REDIS_URL

    # 文件上传配置
    MAX_CONTENT_LENGTH=500*1024*1024
    UPLOAD_FOLDER='/tmp/uploads'
    ALLOWED_EXTENSIONS= {'mp4', 'avi', 'mov', 'mkv', 'pdf', 'doc', 'docx', 'ppt', 'pptx', 'jpg', 'jpeg', 'png', 'gif'}

    # 生产环境密钥检查
    def __init__(self):
        if not self.SECURE_KEY or self.SECURE_KEY =='dev-secret-key':
            raise ValueError('SECURE_KEY必须设置为安全的随机值')
