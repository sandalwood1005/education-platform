from flask import Blueprint,request,jsonify
from flask_jwt_extended import jwt_required,get_jwt_identity
from app import db
from ..models import Chapter,Lesson,Course,CourseStatus,LessonType,User

chapter_bp=Blueprint('chapter',__name__,url_prefix='/api/courses/<int:course_id>')


@chapter_bp.route('/chapters',methods=['POST'])
@jwt_required()
def create_chapter(course_id):
    """创建课程章节(教师、管理员权限)"""
    data=request.json
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)
    course=Course.query.get_or_404(course_id)
    if current_user_id!=course.teacher_id and not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'无权限操作此课程'})
    
    chapter = Chapter(
        title=data['title'],
        description=data.get('description',""),
        order=data['order'],
        course_id=course_id,
        is_published=data.get('is_published', False)
    )
    
    db.session.add(chapter)
    db.session.commit()
    
    return jsonify(chapter.to_dict()), 201

@chapter_bp.route('/chapters/<int:chapter_id>/delete',methods=['DELETE'])
@jwt_required()
def delete_chapter(course_id,chapter_id):
    """删除章节(教师、管理员权限)"""
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)
    course=Course.query.get_or_404(course_id)
    chapter=Chapter.query.get_or_404(chapter_id)

    if current_user_id!=course.teacher_id and not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'无权限操作此课程'})
    
    db.session.delete(chapter)
    db.session.commit()
    return jsonify({'message':'章节已删除'}),200

@chapter_bp.route('/chapters/<int:chapter_id>',methods=['PUT'])
@jwt_required()
def update_chapter(course_id,chapter_id):
    """更新章节(教师、管理员权限)"""
    data=request.json
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)
    course=Course.query.get_or_404(course_id)
    chapter=Chapter.query.get_or_404(chapter_id)
    
    # 权限检查
    if current_user_id!=course.teacher_id and not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'无权限操作此课程'}),403
    
    chapter.title=data.get('title',chapter.title)
    chapter.description=data.get('description',chapter.description)
    chapter.order=data.get('order',chapter.order)
    chapter.is_published=data.get('is_published',chapter.is_published)
    db.session.commit()
    return jsonify({'message':'章节已更新'}),200

@chapter_bp.route('/chapters',methods=['GET'])
@jwt_required()
def get_chapters(course_id):
    """获取课程章节"""

    course=Course.query.get_or_404(course_id)
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)

    # 权限检查(未发布课程只能教师或管理员查看)
    if course.status!=CourseStatus.PUBLISHED :
        if current_user_id!=course.teacher_id and not any(role.name=='admin' for role in user.roles):
            return jsonify({'error':'无权限获取该课程的章节'}),403
    
    
    chapters=Chapter.query.filter_by(course_id=course_id).order_by(Chapter.order).all()

    return jsonify([{
        **chapter.to_dict(),
        'lessons':[lesson.to_dict() for lesson in chapter.lessons if lesson.is_published or current_user_id==course.teacher_id or any(role.name=='admin' for role in user.roles)]
    }for chapter in chapters]),200


@chapter_bp.route('/chapters/<int:chapter_id>/lessons',methods=['POST'])
@jwt_required()
def create_lesson(course_id,chapter_id):
    """创建课时(教师、管理员权限)"""
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)
    chapter=Chapter.query.filter_by(id=chapter_id).first()
    if not chapter:
        return jsonify({'error':'无此章节'}),404
    data=request.json
    if chapter.course.teacher_id!=current_user_id and not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'无此权限'})
    lesson = Lesson(
        title=data['title'],
        content=data.get('content'),
        lesson_type=LessonType(data['lesson_type']),
        duration=data.get('duration', 0),
        order=data['order'],
        chapter_id=chapter_id,
        is_published=data.get('is_published', False),
        is_free=data.get('is_free', False)
    )
    
    db.session.add(lesson)
    db.session.commit()
    
    return jsonify(lesson.to_dict()), 201

@chapter_bp.route('/chapters/<int:chapter_id>/lessons/<int:lesson_id>/delete',methods=['DELETE'])
@jwt_required()
def delete_lesson(course_id,chapter_id,lesson_id):
    """删除课时(教师、管理员权限)"""
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)
    chapter=Chapter.query.get_or_404(chapter_id)
    lesson=Lesson.query.get_or_404(lesson_id)

    if chapter.course.teacher_id!=current_user_id and not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'无此权限'})
    
    db.session.delete(lesson)
    db.session.commit()
    return jsonify({'message':'课时已删除'}),200

@chapter_bp.route('/chapters/<int:chapter_id>/lessons/<int:lesson_id>',methods=['PUT'])
@jwt_required()
def update_lesson(course_id,chapter_id,lesson_id):
    """更新课时(教师、管理员权限)"""
    data=request.json
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)
    chapter=Chapter.query.get_or_404(chapter_id)
    lesson=Lesson.query.get_or_404(lesson_id)
    
    if chapter.course.teacher_id!=current_user_id and not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'无此权限'})
    
    lesson.title=data.get('title',lesson.title)
    lesson.content=data.get('content',lesson.content)
    if 'lesson_type' in data:
        lesson.lesson_type=LessonType(data['lesson_type'])
    lesson.duration=data.get('duration',lesson.duration)
    lesson.order=data.get('order',lesson.order)
    lesson.is_published=data.get('is_published',lesson.is_published)
    lesson.is_free=data.get('is_free',lesson.is_free)
    db.session.commit()
    return jsonify({'message':'课时已更新'}),200

@chapter_bp.route('/lessons/<int:lesson_id>',methods=['GET'])
@jwt_required()
def get_lesson(course_id,lesson_id):
    """获取课时详情"""
    current_user_id=int(get_jwt_identity())
    user=User.query.get_or_404(current_user_id)
    lesson=Lesson.query.get_or_404(lesson_id)
    if not lesson.is_published:
        if current_user_id!=lesson.chapter.course.teacher_id and not any(role.name=='admin' for role in user.roles):
            return jsonify({'error':'无此权限'}),403
    
    lesson_data=lesson.to_dict()

    if lesson.lesson_type==LessonType.VIDEO and not lesson.is_free:
        pass

    return jsonify(lesson_data),200



