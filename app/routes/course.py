from flask import Blueprint,request,jsonify
from flask_jwt_extended import jwt_required,get_jwt_identity
from app import db
from ..models import Course,CourseCategory,Tag,CourseStatus,User

course_bp=Blueprint('courses',__name__,url_prefix='/api/courses')

@course_bp.route('/',methods=['GET'])
@jwt_required()
def get_courses():
    """获取课程列表（支持筛选）"""
    page=request.args.get('page',1,type=int)
    category_id=request.args.get('category_id',type=int)
    status=request.args.get('status')
    level=request.args.get('level')
    tag_id=request.args.get('tag_id',type=int)

    query=Course.query
    if category_id:
        query=query.filter_by(category_id=category_id)
    if status:
        query=query.filter_by(status=CourseStatus(status))
    if level:
        query=query.filter_by(level=level)
    if tag_id:
        query=query.join(Course.tags).filter(Tag.id==tag_id)
    
     # 只返回已发布的课程给普通用户
    current_user_id=get_jwt_identity()
    user=User.query.get_or_404(current_user_id)
    if  not any (role.name=='admin' for role in user.roles):
        query=query.filter(status==CourseStatus.PUBLISHED)
       
    courses=query.paginate(page=page,per_page=20,error_out=False)
    return jsonify({
        'courses':[course.to_dict() for course in courses.items],
        'total':courses.total,
        'pages':courses.pages
    }),200

@course_bp.route('/',methods=['POST'])
@jwt_required()
def create_course():
    """创建课程(教师、管理员权限)"""
    current_user_id=get_jwt_identity()
    data=request.json
    user=User.query.get(current_user_id)

    if not any(role.name in ['teacher', 'admin'] for role in user.roles):
        return jsonify({'error': '需要教师或管理员权限'}), 403

    if any(role.name == 'admin' for role in user.roles):
        # 管理员可以为任何教师创建课程
        if 'teacher_id' not in data:
            return jsonify({'error': '需要指定教师ID'}), 400
        if not User.query.get(data['teacher_id']):
            return jsonify({'error': '指定的教师不存在'}), 400
        data['created_by'] = current_user_id
    else:
        # 普通教师只能创建自己的课程
        data['teacher_id'] = current_user_id
        data['created_by'] = current_user_id
    
    course=Course(
        title=data['title'],
        subtitle=data.get('subtitle',""),
        description=data.get('description'," "),
        price=data.get('price',0),
        level=data.get('level','beginner'),
        category_id=data['category_id'],
        teacher_id=data['teacher_id'],
        created_by=data['created_by'],
        tags=[Tag.query.get(tag_id) for tag_id in data['tag_ids']]
    )
    db.session.add(course)
    db.session.commit()
    return jsonify(course.to_dict()),201

@course_bp.route('/<int:course_id>',methods=["GET"])
@jwt_required()
def get_course(course_id):
    """获取课程详情(支持未发布课程的教师和创建者访问)"""

    course=Course.query.get_or_404(course_id)

    if course.status != CourseStatus.PUBLISHED:
        current_user_id = int(get_jwt_identity())
        user=User.query.get_or_404(current_user_id)
        if not current_user_id :
            return jsonify({'error': '用户不存在'}), 404
        if course.teacher_id!=current_user_id and course.created_by!=current_user_id and not any(role.name=='admin' for role in user.roles):
            return jsonify({'error':'无权限获取此课程详情'}),403
    course_data=course.to_dict()
    course_data['chapters']=[chapter.to_dict() for chapter in course.chapters]

    return jsonify(course_data),200

@course_bp.route('/<int:course_id>/publish',methods=['POST'])
@jwt_required()
def publish_course(course_id):
    """发布课程(管理员、教师权限)"""
    current_user_id=get_jwt_identity()
    course=Course.query.get_or_404(course_id)
    
    if course.teacher_id!=current_user_id and course.created_by!=current_user_id:
        return jsonify({'error':'无权限发布此课程'})
    
    course.publish()
    db.session.commit()
    return jsonify({
        'message':'课程已发布',
        'course':course.to_dict()
    }),200

@course_bp.route('/<int:course_id>/delete',methods=['DELETE'])
@jwt_required()
def delete_course(course_id):
    """删除课程(教师或管理员权限)"""
    current_user_id=get_jwt_identity()
    course=Course.query.get_or_404(course_id)
    user=User.query.get_or_404(current_user_id)
    if not any (role.name in ['teacher','admin'] for role in user.roles):
        return jsonify({'error':'需要教师或管理员权限'}),403
    db.session.delete(course)
    db.session.commit()
    return jsonify({'message':'课程已删除'}),200

@course_bp.route('/categories',methods=['GET'])
def get_categories():
    """获取课程分类"""
    categories=CourseCategory.query.all()
    return jsonify([{
        'id':cat.id,
        'name':cat.name,
        'description':cat.description
    }for cat in categories]),200

@course_bp.route('/categories',methods=['POST'])
@jwt_required()
def created_category():
    """创建课程分类(管理员权限)"""

    current_user_id=get_jwt_identity()
    user=User.query.get(current_user_id)
    if not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'需要管理员权限'}),403
    
    data=request.json
    if CourseCategory.query.filter_by(name=data['name']).first():
        return jsonify({'error':'课程分类已存在'}),400
    category=CourseCategory(
        name=data['name'],
        description=data.get('description','')
    )
    
    db.session.add(category)
    db.session.commit()
    return jsonify({
        'message':'课程分类已创建',
        'category_name':data['name'],
    }),201

@course_bp.route('/delete_category/<int:category_id>',methods=['DELETE'])
@jwt_required()
def delete_category(category_id):
    """删除课程分类(管理员权限)"""

    current_user_id=get_jwt_identity()
    user=User.query.get_or_404(current_user_id)
    if not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'需要管理员权限'}),403
    
    category=CourseCategory.query.get_or_404(category_id)
    db.session.delete(category)
    db.session.commit()
    return jsonify({
        'message':'课程分类已删除'
    }),200
#这一个模块可以添加一个逻辑——通过email以及用户登录时告诉使用这个分类的用户这个分类已经删除，请选择新的分类

@course_bp.route('/tags',methods=['POST'])
@jwt_required()
def create_tag():
    """创建标签(管理员权限)"""
    current_user_id=get_jwt_identity()
    user=User.query.get(current_user_id)
    if not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'需要管理员权限'}),403
    data=request.json
    if Tag.query.filter_by(name=data['name']).first():
        return jsonify({'error':'标签已存在'}),400
    tag=Tag(
        name=data['name'],
    )
    db.session.add(tag)
    db.session.commit()
    return jsonify({
        'message':'标签已创建',
        'tag_name':data['name']
    }),201

@course_bp.route('/tags',methods=['GET'])
@jwt_required()
def get_tags():
    """获取标签列表"""
    tags=Tag.query.all()
    return jsonify([{
        'id':tag.id,
        'name':tag.name
    }for tag in tags]),200

@course_bp.route('/delete_tag/<int:tag_id>',methods=['DELETE'])
@jwt_required()
def delete_tag(tag_id):
    """删除课程标签(管理员权限)"""

    current_user_id=get_jwt_identity()
    user=User.query.get_or_404(current_user_id)
    if not any(role.name=='admin' for role in user.roles):
        return jsonify({'error':'需要管理员权限'}),403
    
    tag=CourseCategory.query.get_or_404(tag_id)
    db.session.delete(tag)
    db.session.commit()
    return jsonify({
        'message':'课程标签已删除'
    }),200

