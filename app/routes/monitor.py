from flask import Blueprint,jsonify
from app import db,redis_client
from flask_jwt_extended import jwt_required
import os
import psutil
from datetime import datetime

monitor_bp=Blueprint('monitor',__name__,url_prefix='/api/monitor')
@monitor_bp.route('/system_status', methods=['GET'])
@jwt_required()
def get_system_status():
    """获取系统状态"""

    # 系统资源
    cpu_percent=psutil.cpu_percent(interval=1)
    memory=psutil.virtual_memory()
    disk=psutil.disk_usage('/')

    # 数据库状态
    try:
        db.session.execute('SELECT 1')
        db_status='正常'
    except Exception as e:
        db_status=f'error:{str(e)}'

    # redis状态
    try:
        redis_client.ping()
        redis_client_status='正常'
    except Exception as e:
        redis_client_status=f'error:{str(e)}'
    
    return jsonify({
        'system':{
            'cpu_percent':cpu_percent,
            'memory_percent':memory.percent,
            'disk_percent':disk.percent,
            'uptime':os.times().system
        },
        'server':{
            'db_status':db_status,
            'redis_client_status':redis_client_status
        },
        'timestamp':datetime.utcnow().isoformat()

    }),200

