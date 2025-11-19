from flask import Blueprint,jsonify,request
from flask_jwt_extended import jwt_required,get_jwt_identity
from app import db
from ..models import Enrollment,LearningProgress,WatchSession,Lesson
from datetime import datetime

progress_bp=Blueprint('progress',__name__,url_prefix='/api/progress')

@progress_bp.route('/enroll/<int:course_id>',methods=['POST'])
@jwt_required()
def enroll_course(course_id):
    """学生选课"""
    current_user_id=get_jwt_identity()

    existing=Enrollment.query.filter_by(
        user_id=current_user_id,
        course_id=course_id
    ).first()

    if existing:
        return jsonify({'error':'已经加入该课程'}),400
    
    enrollment=Enrollment(
        user_id=current_user_id,
        course_id=course_id,
        enrolled_at=datetime.utcnow()
    )
    db.session.add(enrollment)
    db.session.commit()
    return jsonify({'message':'选课成功'}),201

@progress_bp.route('/my-courses',methods=['GET'])
@jwt_required()
def get_my_courses():
    """获取我的课程"""

    current_user_id=get_jwt_identity()
    enrollments=Enrollment.query.filter_by(user_id=current_user_id).all()

    return jsonify([{
        **enrollment.to_dict(),
        'course':enrollment.course.to_dict()
    } for enrollment in enrollments]),200

@progress_bp.route('/lesson/<int:lesson_id>',methods=['POST'])
@jwt_required()
def update_lesson_progress(lesson_id):
    """更新课时进度(实现断点续看)"""
    current_user_id=int(get_jwt_identity())
    lesson=Lesson.query.get_or_404(lesson_id)
    data=request.json

    # 健壮性判断
    if not lesson.chapter or not lesson.chapter.course_id:
        return jsonify({'error': '课时未关联课程'}), 400
    enrollment=Enrollment.query.filter_by(
        user_id=current_user_id,
        course_id=lesson.chapter.course_id
    ).first()
    if not enrollment:
        return jsonify({'error':'未加入该课程'}),403

    progress=LearningProgress.query.filter_by(
        enrollment_id=enrollment.id,
        lesson_id=lesson_id
    ).first()

    if not progress:
        progress=LearningProgress(
            enrollment_id=enrollment.id,
            lesson_id=lesson_id
        )
        db.session.add(progress)
    
    progress.update_position(
        last_position_seconds=data.get('last_position',0),
        delta_watch_seconds=data.get('watch_time',0),
        lesson_duration_seconds=lesson.duration *60 if lesson.duration else 0

    )

    delta_watch_seconds=data.get('watch_time',0)
    # 添加观看记录
    if delta_watch_seconds >0:
        watch_session=WatchSession(
            user_id=current_user_id,
            lesson_id=lesson_id,
            course_id=lesson.chapter.course_id,
            duration=data.get('watch_time'),
            device=request.headers.get('User-Agent'),
            ip_address=request.remote_addr
        )
    db.session.add(watch_session)
    enrollment.recalc_overall_progress()
    db.session.commit()
    return jsonify(progress.to_dict()),200

@progress_bp.route('/course/<int:course_id>/overview',methods=['GET'])
@jwt_required()
def get_course_overview(course_id):
    """获取课程进度概览"""
    current_user_id=get_jwt_identity()
    enrollment=Enrollment(
        user_id=current_user_id,
        course_id=course_id
    )
    progresses=LearningProgress.query.filter_by(enrollment_id=enrollment.id).all()

    return jsonify({
        'overall_progress':enrollment.overall_progress,
        'completed':enrollment.completed,
        'lesson_progress':[p.to_dict()for p in progresses]
    })
