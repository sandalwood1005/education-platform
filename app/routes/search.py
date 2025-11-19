from flask import Blueprint,request,jsonify
from flask_jwt_extended import jwt_required
from app import es_client
from elasticsearch_dsl import Search, Q

search_bp=Blueprint('search',__name__,url_prefix='/api/search')

@search_bp.route('/courses',methods=['GET'])
@jwt_required()
def search_courses():
    """搜索课程"""
    query=request.args.get('q','')
    category=request.args.get('category','')
    level=request.args.get('level','')
    page=request.args.get('page',1,type=int)
    per_page=request.args.get('per_page',20,type=int)

    s=Search(using=es_client,index='courses')
    
    # 构建多字段查询
    if query:
        s=s.query(
            'multi_match',
            query=query,
            fields=['title^3','subtitle^2','description','tags^2']         
        )
    
    # 过滤器，在搜索过后可进行筛选，也可直接进行筛选
    filters=[]
    if category:
        filters.append(Q('term',category=category))

    if level:
        filters.append(Q('term',level=level))
    
    if filters:
        s.query('bool',filter=filters)
    
    # 分页和高亮
    s=s[(page-1)*per_page:page*per_page]
    s=s.highlight('title','subtitle','description')

    response=s.execute()

    result=[]
    for hit in response:
        result.append({
            'id':hit.meta.id,
            'title':hit.title,
            'subtitle':getattr(hit,'subtitle',''),
            'description':getattr(hit,'description',''),
            'cover_image':getattr(hit,'cover_image',''),
            'category':getattr(hit,'category',''),
            'level':getattr(hit,'level',''),
            'student_count':getattr(hit,'student_count',0),
            'rating':getattr(hit,'rating',0),
            'highlight':hit.meta.highlight
        })
    
    return jsonify({
        'query':query,
        'total':response.hits.total.value,
        'courses':result,
        'page':page,
        'per_page':per_page
    }),200

@search_bp.route('/lessons',methods=['GET'])
@jwt_required()
def search_lessons():
    """搜索课时 """
    query=request.args.get('q','')
    course_id=request.args.get('course_id',type=int) #用作筛选
    is_free=request.args.get('is_free',type=bool)
    duration_min=request.args.get('duration_min',type=float)
    duration_max=request.args.get('duration_max',type=float)
    lesson_type=request.args.get('lesson_type')
    page=request.args.get('page',1,type=int)
    per_page=request.args.get('per_page',20,type=int)

    s=Search(using=es_client,index='lessons')

    if query:
        s=s.query(
            'multi_match',
            query=query,
            fields=['title^2','content','search_index']
        )
    
    filters=[]
    if course_id:
        filters.append(Q('term',course_id=course_id))
    if is_free:
        filters.append(Q('term',is_free=is_free))
    if lesson_type:
        filters.append(Q('term',lesson_type=lesson_type))
    if duration_min is not None or duration_max is not None:
        duration_range={}
        if duration_min:
            duration_range['gte']=duration_min
        if duration_max:
            duration_range['lte']=duration_max
        
        filters.append(Q('range',duration=duration_range))
    if filters:
        s.query('bool',filter=filters)

    s=s[(page-1)*per_page:page*per_page]
    s=s.highlight('title')

    response=s.execute()


    result=[]
    for hit in response:
        # 处理内容预览
        content=getattr(hit,'content','')
        content_preview=content[:200] if len(content)>200 else content
        result.append({
            'id':hit.meta.id,
            'title':hit.title,
            'content_preview':content_preview,
            'lesson_type':getattr(hit,'lesson_type',''),
            'course_id': getattr(hit, 'course_id', ''),
            'chapter_id': getattr(hit, 'chapter_id', ''),
            'duration': getattr(hit, 'duration', 0),  # 新增返回时长
            'is_free': getattr(hit, 'is_free', False),
            'is_published': getattr(hit, 'is_published', True),
            'highlight': getattr(hit.meta, 'highlight', {})
        })
    return jsonify({
        'result':result,
        'total':response.hit.total.value,
        'filters_used':{ #返回使用的筛选条件
            'query':query,
            'is_free':is_free,
            'lesson_type':lesson_type,
            'duration_min':duration_min,
            'duration_max':duration_max,
            'course_id':course_id
        }
    }),200

