from flask import jsonify,Blueprint
from flask_jwt_extended import jwt_required
from app import redis_client
import json

cache_bp=Blueprint('cache',__name__,url_prefix='/api/cache')

@cache_bp.route('/popular_courses',methods=['GET'])
@jwt_required()
def get_popular_courses():
    """获取热门课程"""

    cached=redis_client.get('popular_courses')
    if cached:
        return jsonify(json.loads(cached))
    
    from models import Course,CourseStatus
    courses=Course.query.filter_by(status=CourseStatus.PUBLISHED).order_by(Course.student_count.desc()).limit(10).all()
    popular_courses=[course.to_dict() for course in courses]

    redis_client.setex('popular_courses',3600,json.dumps(popular_courses))

    return jsonify(popular_courses),200

@cache_bp.route('/clear/<string:key>',methods=['DELETE'])
@jwt_required()
def clear_cache(key):
    """清除缓存"""

    redis_client.delete(key)
    return jsonify({'message':f'缓存{key}已清除'}),200
    


