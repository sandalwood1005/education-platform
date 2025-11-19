from flask import Flask,jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_cors import CORS
from elasticsearch import Elasticsearch
from minio import Minio
from flask_socketio import SocketIO
import redis

# 不在模块顶层创建 app 和 socketio，全部延迟到 create_app
db=SQLAlchemy()
bcrypt=Bcrypt()
jwt=JWTManager()
migrate=Migrate()
cors=CORS()
socketio=None
redis_client=None
minio_client=None
es_client=None


def create_app(config_name='default'):
    app = Flask(__name__)

    # 加载配置
    from config import config
    app.config.from_object(config[config_name])

    # 初始化扩展
    initialize_extensions(app)

    # 初始化 SocketIO（延迟到此处，避免全局提前创建）
    global socketio
    from app.celery_app import init_celery
    socketio = SocketIO(app)
    app.socketio = socketio  # 挂载到 app 上，便于外部访问
    # 初始化 celery（如需）
    app.celery = init_celery(app)

    # 注册蓝图
    from .routes import register_blueprints
    register_blueprints(app)

    # 注册错误处理
    register_error_handlers(app)

    # 创建数据库表
    with app.app_context():
        db.create_all()
        create_default_roles()

    return app

def initialize_extensions(app):
    """初始化扩展"""

    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app,db)
    cors.init_app(app)

    # 初始化redis
    global redis_client
    redis_client=redis.from_url(app.config['REDIS_URL'])

    # 初始化Minio
    global minio_client
    minio_client=Minio(
        app.config['MINIO_ENDPOINT'],
        access_key=app.config['MINIO_ACCESS_KEY'],
        secret_key=app.config['MINIO_SECRET_KEY'],
        secure=app.config['MINIO_SECURE']
    )

    # 初始化Elasticsearch
    global es_client
    es_client=Elasticsearch(app.config['ELASTICSEARCH_URL'])

    # 确保Minio桶存在
    if not minio_client.bucket_exists(app.config['BUCKET_NAME']):
        minio_client.make_bucket(app.config['BUCKET_NAME'])
    
def register_error_handlers(app):
    """注册错误处理"""

    @app.errorhandler(404)
    def not_found(e):
        return {'error':'资源未找到'},404
        
    @app.errorhandler(500)
    def internal_server_error(e):
        return {'error':'服务器内部错误'},500
        
    @app.errorhandler(403)
    def forbidden(e):
        return {'error':'权限不足'},403

def create_default_roles():
    """创建默认角色"""

    from .models import Role,Permission

    if Role.query.first() is not None:
        return 
    
    # 创建权限
    permissions={
        'create_course':'创建课程',
        'edit_course':'编辑课程',
        'publish_course':'发布课程',
        'audit_course':'审核课程',
        'user_manage':'用户管理',
        'system_config':'系统配置'
    }
    
    permission_objs={}

    for code,desc in permissions.items():
        perm=Permission.query.filter_by(code=code).first()
        if perm is None:
            perm=Permission(name=desc,code=code,description=desc)
            db.session.add(perm)
        permission_objs[code]=perm
    
    # 创建角色
    roles={
        'student':['create_course'],
        'teacher':['create_course','edit_course','publish_course'],
        'reviewer':['audit_course'],
        'admin':list(permissions.keys())
    }

    for role_name,perm_codes in roles.items():
        role=Role.query.filter_by(name=role_name).first()
        if role is None:
            role=Role(name=role_name,description=f'{role_name}角色')
            db.session.add(role)

        for code in perm_codes:
            if code in permission_objs:
                role.permissions.append(permission_objs[code])
    
    db.session.commit()