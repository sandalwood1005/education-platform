from flask import Blueprint,request,jsonify
from flask_jwt_extended import jwt_required,get_jwt_identity
from app import db
from ..models import User,Course,CourseAudit,CourseStatus

"""系统管理模块"""
admin_bp=Blueprint('admin',__name__,url_prefix='/api/admin')

@admin_bp.route('/users',methods=['GET'])
@jwt_required()
def get_users():
    """管理员获取用户列表"""
    current_user_id=get_jwt_identity()
    current_user=User.query.get_or_404(current_user_id)

    if  not any (role.name=='admin' for role in current_user.roles):
        return jsonify({'message':'权限不足'}),403
    
    page=request.args.get('page',1,type=int)
    users=User.query.paginate(page=page,per_page=20,error_out=False)

    return jsonify({
        'users':[user.to_dict() for user in users.items],
        'total':users.total
    })

@admin_bp.route('/courses/audit',methods=['GET'])
@jwt_required()
def get_pending_audits():
    """获取待审核的课程"""
    current_user_id=get_jwt_identity()
    current_user=User.query.get_or_404(current_user_id)
    
    if not any(role.name in ['admin','reviewer'] for role in current_user.roles):
        return jsonify({'message':'需要管理员权限'})
    
    pending_courses=Course.query.filter_by(status=CourseStatus.UNDER_REVIEW).all()
    return jsonify([course.to_dict() for course in pending_courses])

@admin_bp.route('/courses/<int:course_id>/audit',methods=['POST'])
@jwt_required()
def audit_course(course_id):
    """管理员审核课程"""
    current_user_id=get_jwt_identity()
    data=request.json
    course=Course.query.get_or_404(course_id)
    course_audit=CourseAudit(
        course_id=course_id,
        reviewer_id=current_user_id,
        status=data.get('status'),
        comment=data.get('comment',{})
    )
    
    # 更新课程状态
    if data['status']=='approved':
        course.status=CourseStatus.PUBLISHED
    elif data['status']=='rejected':
        course.status=CourseStatus.DRAFT
    
    db.session.add(course_audit)
    db.session.commit()
    return jsonify({
        'message':'课程已审核',
        'audit':{
            'id':course_audit.id,
            'status':course_audit.status,
            'comment':course_audit.comment
        },
    }),200
