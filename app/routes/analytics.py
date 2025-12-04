from flask import  jsonify,Blueprint
from app import db
from flask_jwt_extended import jwt_required,get_jwt_identity
from ..models import WatchSession,LearningProgress,User,Course,Chapter,Enrollment
from datetime import datetime,timedelta
from sqlalchemy import func

analytics_bp=Blueprint('analytics',__name__,url_prefix='/api/analytics')

@analytics_bp.route('/dashboard',methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    """获取仪表盘统计数据"""
    
    current_user_id=get_jwt_identity()
    user=User.query.get(current_user_id)

    is_teacher=any(role.name=='teacher' for role in user.roles)
    is_admin=any(role.name=='admin' for role in user.roles)

    stats={}
    if is_teacher:
        stats['teaching_stats']=get_teaching_stats(current_user_id)
    
    if is_admin:
        stats['admin_stats']=get_platform_stats(current_user_id)
    
    stats['student_stats']=get_student_stats(current_user_id)

    return jsonify(stats),200

def get_teaching_stats(teacher_id):
    """获取教师统计数据"""

    # 课程统计
    course_stats=db.session.query(
        func.count(Course.id).label('total_courses'),
        func.sum(Course.student_count).label('total_students'),
        func.avg(Course.rating).label('avg_rating')
    ).filter(Course.teacher_id==teacher_id).first()

    # 该教师所教的课程近三十天被别人观看的时长
    thirty_days_ago=datetime.utcnow()-timedelta(days=30)
    recent_watch_time=WatchSession.query(func.sum(WatchSession.duration)).filter(
        WatchSession.lesson.has(chapter=Chapter.course.has(teacher_id=teacher_id)),
        WatchSession.started_at>=thirty_days_ago
    ).scalar() or 0

    return jsonify({
        'total_course':course_stats.total_course,
        'total_students':course_stats.total_students,
        'avg_rating':round(float(course_stats.avg_rating),2),
        'recent_watch_time_minutes':recent_watch_time//60
    })

def get_platform_stats():
    """获取平台统计信息"""
    total_courses=Course.query.count()
    total_users=User.query.count()
    total_enrollments=Enrollment.query.count()

    # 今日活跃用户
    today=datetime.utcnow().date()
    today_active=db.session.query(WatchSession.user_id).filter(
        func.date(WatchSession.started_at)==today
    ).distinct().count()

    return jsonify({
        'total_courses':total_courses,
        'total_users':total_users,
        'total_enrollments':total_enrollments,
        'today_active_users':today_active
    })

def get_student_stats(student_id):
    """获取学生统计信息"""

    # 学习进度/课程进度
    enrollments=Enrollment.query.filter_by(user_id=student_id).all()
    total_progress=sum(e.overall_progress for e in enrollments)
    avg_progress=total_progress/len(enrollments)

    # 学习时长
    total_watch_time=db.session.query(func.sum(WatchSession.duration)).filter(WatchSession.user_id==student_id).scalar() or 0

    # 近几天学习的课程
    recent_sessions=db.session.query.filter_by(user_id=student_id).order_by(WatchSession.started_at.desc()).limit(5).all()

    recent_courses=[]
    for session in recent_sessions:
        course=session.lesson.chapter.course
        recent_courses.append({
            'id':course.id,
            'title':course.title,
            'watch_time':session.duration,
            'last_accessed':session.started_at.isoformat()
        })
    
    return jsonify({
        'total_watch_minutes':total_watch_time//60,
        'completed_courses':sum(1 for enrollment in enrollments if enrollment.completed),
        'recent_courses':recent_courses,
        'enrolled_courses':len(enrollments),
        'avg_progress':round(avg_progress,2)
    })

@analytics_bp.route('/learning-report/<int:course_id>',methods=['GET'])
@jwt_required()
def get_learning_report(course_id):
    """生成学习报告"""

    current_user_id=get_jwt_identity()
    enrollment=Enrollment.query.filter_by(
        user_id=current_user_id,
        course_id=course_id
    ).first()

    # 课程学习进度详情,得到的是课程的每一个课时的进度详情
    progress_details=LearningProgress.query.filter_by(enrollment_id=enrollment.id)

    # 这门课程的学习时间分布/每日学习时间
    time_distributions=db.session.query(
        func.date(WatchSession.started_at).label('date'),
        func.sum(WatchSession.duration).label('watch_time')
    ).filter(
        WatchSession.user_id==current_user_id,
        WatchSession.lesson.has(chapter=Chapter.course.has(id=course_id))
    ).group_by(func.date(WatchSession.started_at)).all()

    report={
        'course_progress':enrollment.overall_progress,
        'total_lessons':len(progress_details),
        'completed_lessons':sum(1 for p in progress_details if p.completed),
        'total_study_minutes':sum(p.watch_time for p in progress_details)//60,
        'time_distribution':[{
            'date':time_distribution.date,
            'watch_time':time_distribution.watch_time//60
        }for time_distribution in time_distributions],
        'start_date':enrollment.enrolled_at.isoformat(),
        'last_accessed':enrollment.last_accessed.isoformat() if enrollment.last_accessed else None
    }

    report['recommendations']=get_learning_recommendations(report)

    return jsonify(report),200

def get_learning_recommendations(report):
    """生成学习建议"""

    recommendations=[]
    
    if report['overall_progress']<30:
        recommendations.append("您刚刚开始学习这门课程，建议制定一个学习计划，每天保持学习节奏。")
    
    if report['total_study_minutes']<60:
        recommendations.append("学习时间较短，建议增加每周的学习时间以达到更好的效果。")
    
    if report['time_distribution'] and len(report['time_distribution'])<3: #这是指这门课的学习天数少于3天
        recommendations.append("学习频率可以适当增加,建议每周学习3次以上以保持知识连贯性。")
    
    return recommendations
    
    


    