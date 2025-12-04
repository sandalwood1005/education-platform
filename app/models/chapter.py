from app import db
from datetime import datetime
import enum



class Chapter(db.Model):

    """
    课程章节表：
    - 每门课程包含多个章节；
    - 每个章节下包含多个课时(Lesson);
    - 顺序由 `order_index` 控制。
    """
    __tablename__='chapters'

    id=db.Column(db.Integer,primary_key=True)
    title=db.Column(db.String(200),nullable=False)
    description=db.Column(db.Text,nullable=True)
    order=db.Column(db.Integer,nullable=False) #章节顺序
    is_published=db.Column(db.Boolean,default=False)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
    updated_at=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

    # 关系
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'),nullable=False)
    course=db.relationship('Course',back_populates='chapters')
    lessons=db.relationship('Lesson',back_populates='chapter')

    __table_args__=(
        db.UniqueConstraint('course_id','order',name='unique_chapter_order'),
    )
    def to_dict(self):
        return {
            'id':self.id,
            'title':self.title,
            'description':self.description,
            'order':self.order,
            'is_published':self.is_published,
            'lesson_count':len(self.lessons)
        }
    
    def __repr__(self):
        return f'<Chapter id={self.id},title={self.title},order={self.order}>'

class LessonType(enum.Enum):
    VIDEO='video'
    ARTICLE='article'
    QUIZ='quiz'
    ASSIGNMENT='assignment'

class Lesson(db.Model):
    """
    课时表(Lesson):
    - 每个章节包含多个课时;
    - 可为视频、文章、测验、作业;
    - 视频课支持断点续看;
    - 对应 Celery 异步任务（视频转码）和 MinIO 存储链接。
    """


    __tablename__='lessons'

    id=db.Column(db.Integer,primary_key=True)
    title=db.Column(db.String(200),nullable=False)
    content=db.Column(db.Text,nullable=True)
    lesson_type=db.Column(db.Enum(LessonType),nullable=False)
    duration=db.Column(db.Float,default=0.00)
    video_url=db.Column(db.String(500),nullable=True) # MinIO 视频路径
    resources_urls=db.Column(db.JSON) #附件资源
    previewable=db.Column(db.Boolean,default=True) #是否可试看
    preview_time=db.Column(db.Float,default=180) #单位 秒
    is_published=db.Column(db.Boolean,default=False)
    search_index=db.Column(db.Text) #Elasticsearch 用字段（全文索引内容）
    order=db.Column(db.Integer,nullable=False)
    is_free=db.Column(db.Boolean,default=False)

    # celery任务/视频转码
    media_id=db.Column(db.Integer,db.ForeignKey('media_files.id'))
    media_task_id=db.Column(db.Integer,db.ForeignKey('video_transcode_tasks.id'))


    # 关系
    chapter_id=db.Column(db.Integer,db.ForeignKey('chapters.id'),nullable=False)
    chapter=db.relationship('Chapter',back_populates='lessons')
    progress=db.relationship('LearningProgress',backref='lesson',cascade='all,delete-orphan')
    watch_sessions=db.relationship('WatchSession',back_populates='lesson',cascade='all,delete-orphan')
    __table_args__=(
        db.UniqueConstraint('chapter_id','order',name='unique_lesson_order'),
    )
    __table_args__=(
        db.Index('ix_lesson_chapter_published','chapter_id','is_published'),
        db.Index('ix_lesson_type_published','lesson_type','is_published')
    )

    def to_dict(self,include_progress=False):
        data={
            'id':self.id,
            'title':self.title,
            'content':self.content,
            'lesson_type':self.lesson_type.value,
            'duration':self.duration,
            'is_free':self.is_free,
            'duration':self.duration,
            'is_published':self.is_published,
            'video_url':self.video_url,
            'order':self.order
        }
        if include_progress:
            data['progress']=[{
                'user_id':p.enrollment.user_id,
                'progress':p.progress,
                'completed':p.completed
            }for p in self.progress
            ]
        return data

    
    
    def __repr__(self):
        return f'<Lesson id={self.id},title={self.title},order={self.order}>'


    