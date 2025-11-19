from app import db
from datetime import datetime
import enum


class CourseCategory(db.Model):
    __tablename__='course_categories'
    """
    课程类别表（用于课程分类、筛选）
    """

    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(200),unique=True,nullable=False)
    description=db.Column(db.Text,nullable=True)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

    # 一对多关系
    courses=db.relationship('Course',back_populates='category',cascade='all,delete-orphan')


class CourseStatus(enum.Enum):
    DRAFT='draft' # 草稿
    UNDER_REVIEW='review' # 审核中
    PUBLISHED='published' # 已发布
    ARCHIVED='archived' # 已归档
    SUSPENDED='suspended' #已暂停

course_tags = db.Table(
    'course_tags',
    db.Column('course_id', db.Integer, db.ForeignKey('courses.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tags.id'), primary_key=True)
)

class Tag(db.Model):
    """
    标签表：用于课程搜索与推荐
    """
    __tablename__='tags'

    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),unique=True,nullable=False)

    courses=db.relationship('Course',back_populates='tags',secondary='course_tags')

    def __repr__(self):
        return f'<Tag id={self.id},name={self.name}>'

class Course(db.Model):
    __tablename__='courses'
    id=db.Column(db.Integer,primary_key=True)
    title=db.Column(db.String(100),nullable=False)
    subtitle=db.Column(db.String(200),nullable=True)
    description=db.Column(db.Text,nullable=True)
    cover_image=db.Column(db.String(200),nullable=True) #封面图片URL
    price=db.Column(db.Numeric(10,2),default=0.00)
    original_price=db.Column(db.Numeric(10,2))
    status=db.Column(db.Enum(CourseStatus),default=CourseStatus.DRAFT,nullable=False)
    level=db.Column(db.String(50),default='beginner')
    created_date=db.Column(db.DateTime,default=datetime.utcnow)
    updated_date=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)
    published_date=db.Column(db.DateTime,nullable=True)

    # 统计字段
    student_count=db.Column(db.Integer,default=0)
    rating=db.Column(db.Float,default=0.0)
    review_count=db.Column(db.Integer,default=0)
    total_duration=db.Column(db.Integer,default=0) #课程总时长，单位为分钟

    # 关系
    teacher_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    teacher=db.relationship('User',back_populates='courses_teaching',foreign_keys=[teacher_id])
    created_by=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    creator=db.relationship('User',back_populates='created_courses',foreign_keys=[created_by])
    category_id=db.Column(db.Integer,db.ForeignKey('course_categories.id'),nullable=False)
    category=db.relationship('CourseCategory',back_populates='courses')

    chapters=db.relationship('Chapter',back_populates='course',cascade='all,delete-orphan')
    # reviews=db.relationship('CourseAudit',backref='course',cascade='all,delete-orphan')
    ratings=db.relationship('CourseRating',back_populates='course')
    
    # 多对多且通过中间表关联（课程与用户）
    enrollments=db.relationship('Enrollment',back_populates='course',cascade='all,delete-orphan')
    watch_sessions=db.relationship('WatchSession',back_populates='course',cascade='all,delete-orphan')
    learning_records=db.relationship('LearningRecord',back_populates='course')
    live_classes=db.relationship('LiveClass',back_populates='course')
    learning_reports=db.relationship('LearningReport',back_populates='course')

    #多对多
    tags=db.relationship('Tag',back_populates='courses',secondary='course_tags')

    def publish(self):
        """发布课程"""
        self.status=CourseStatus.PUBLISHED
        self.published_date=datetime.utcnow()

    def to_dict(self):
        """简要序列化（用于接口输出）"""

        return{
            'id':self.id,
            'title':self.title,
            'subtitle':self.subtitle,
            'description':self.description,
            'cover_image':self.cover_image,
            'price':float(self.price) if self.price else 0.00,
            'status':self.status.value,
            'level':self.level,
            'student_count':self.student_count,
            'category':self.category.name if self.category else None,
            'tags':[tag.name for tag in self.tags],
            'teacher_id':self.teacher_id,
            'created_by':self.created_by,
        }
    
    def __repr__(self):
        return f'<Course id={self.id},title={self.title},status={self.status.value}>'
    

    
class CourseAudit(db.Model):
    """
    课程审核表：记录课程审核状态与操作人
    """
    __tablename__='course_audits'
    
    id=db.Column(db.Integer,primary_key=True)
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'),nullable=False)
    reviewer_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    status=db.Column(db.String(100),default='pending') #'pending' 'approved' 'rejected'
    comment=db.Column(db.Text)
    reviewed_at=db.Column(db.DateTime,default=datetime.utcnow)

    reviewer=db.relationship('User',back_populates='course_reviews')

    def __repr__(self):
        return f'<CourseAudit id={self.id},course_id={self.course_id},status={self.status}>'
    
class CourseRating(db.Model):
    """
    课程评分表：记录课程评分与操作人
    """
    __tablename__='course_ratings'
    
    id=db.Column(db.Integer,primary_key=True)
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'),nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    rating=db.Column(db.Float,default=0,nullable=False) #0-5分
    comment=db.Column(db.Text)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

    # 关系
    user=db.relationship('User',back_populates='course_ratings')
    course=db.relationship('Course',back_populates='ratings')

    __table_args__=(
        db.UniqueConstraint('course_id','user_id',name='unique_course_rating'),
    )

    




