from app import db
from werkzeug.security import generate_password_hash,check_password_hash
from datetime import datetime
from enum import Enum



class Role(db.Model):
    __tablename__='roles'

    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),unique=True,nullable=False)
    description=db.Column(db.String(200))

    # 关系
    permissions=db.relationship('Permission',backref='roles',secondary='role_permissions')
    users=db.relationship('User',back_populates='roles',secondary='user_roles')

class Permission(db.Model):
    __tablename__='permissions'

    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(100),unique=True,nullable=False)
    description=db.Column(db.String(200))
    code=db.Column(db.String(100),unique=True)

user_roles=db.Table(
    'user_roles',
    db.Column('user_id',db.Integer,db.ForeignKey('users.id')),
    db.Column('role_id',db.Integer,db.ForeignKey('roles.id'))

)

role_permissions=db.Table(
    'role_permissions',
    db.Column('role_id',db.Integer,db.ForeignKey('roles.id')),
    db.Column('permission_id',db.Integer,db.ForeignKey('permissions.id'))
)



class User(db.Model):
    __tablename__='users'


    id=db.Column(db.Integer,primary_key=True)
    username=db.Column(db.String(100),unique=True,nullable=False)
    email=db.Column(db.String(100),unique=True,nullable=False)
    password_hash=db.Column(db.String(300),nullable=False)
    avatar=db.Column(db.String(500)) #头像URL
    bio=db.Column(db.Text) #个人简介
    is_active=db.Column(db.Boolean,default=True)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
    updated_at=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)# 更新时自动设置

    # 一对多
    courses_teaching=db.relationship('Course',back_populates='teacher',foreign_keys='Course.teacher_id')
    created_courses=db.relationship('Course',back_populates='creator',foreign_keys='Course.created_by')
    # comments=db.relationship('Comment',back_populates='author')
    # posts=db.relationship('Post',back_populates='author')
    login_sessions=db.relationship('LoginSession',back_populates='user',cascade='all,delete-orphan')
    profile=db.relationship('UserProfile',back_populates='user',uselist=False,cascade='all,delete-orphan')
    course_reviews=db.relationship('CourseAudit',back_populates='reviewer')
    course_ratings=db.relationship('CourseRating',back_populates='user')
    chat_messages=db.relationship('ChatMessage',back_populates='sender')
    hand_raises=db.relationship('HandRaise',back_populates='student')
    uploaded_files=db.relationship("MediaFile",back_populates='uploader')
    submissions=db.relationship('Submission',back_populates='user')
    notifications=db.relationship('Notification',back_populates='user',cascade='all,delete-orphan')

    # 多对多且通过中间表关联（用户与课程）
    enrollments=db.relationship('Enrollment',back_populates='user',cascade='all,delete-orphan') #用户与课程是多对多，两者通过enrollment中间表关联
    watch_sessions=db.relationship('WatchSession',back_populates='user',cascade='all,delete-orphan')
    learning_records=db.relationship('LearningRecord',back_populates='user')
    learning_events=db.relationship('LearningEvent',back_populates='user')
    live_classes=db.relationship('LiveClass',back_populates='teacher',cascade='all,delete-orphan')
    whiteboard_sessions=db.relationship('WhiteboardSession',back_populates='creator')
    learning_reports=db.relationship('LearningReport',back_populates='user')

    # 多对多
    roles=db.relationship("Role",back_populates='users',secondary='user_roles')
    def set_password(self,password):
        self.password_hash=generate_password_hash(password)
    
    def check_password(self,password):
        return check_password_hash(self.password_hash,password)
    
    def to_dict(self):
        return{
            'id':self.id,
            'username':self.username,
            'roles':[role.name for role in self.roles],
            'avatar':self.avatar,
            'bio':self.bio,
            'created_at':self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<User id={self.id},username={self.username},roles={[role.name for role in self.roles]}>'


class UserProfile(db.Model):
    __tablename__='user_profiles'

    id=db.Column(db.Integer,primary_key=True)
    gender=db.Column(db.Enum('male','female','other'),nullable=True)
    birth_date=db.Column(db.Date)
    address=db.Column(db.String(200))
    bio=db.Column(db.Text)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),unique=True,nullable=False)
    user=db.relationship('User',back_populates='profile')

    # 学生特定字段
    grade=db.Column(db.String(100),nullable=True)
    school=db.Column(db.String(100),nullable=True)
    major=db.Column(db.String(100),nullable=True)

    # 教师特定字段
    expertise=db.Column(db.String(200))
    title=db.Column(db.String(100))
    teaching_experience=db.Column(db.Integer) #教学年限

    def to_dict(self):
        return{
            'id':self.id,
            'gender':self.gender,
            'birth_date':self.birth_date.isoformat() if self.birth_date else None,
            'address':self.address,
            'bio':self.bio,
            'grade':self.grade,
            'school':self.school,
            'major':self.major,
            'expertise':self.expertise,
            'title':self.title,
            'teaching_experience':self.teaching_experience
        }
        

class LoginSession(db.Model):
    __tablename__='login_sessions'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    token=db.Column(db.String(500),nullable=False)
    ip_address=db.Column(db.String(100),nullable=False)
    user_agent=db.Column(db.String(200),nullable=False) #用户代理
    expires_at=db.Column(db.DateTime,nullable=False) #过期时间
    is_active=db.Column(db.Boolean,default=True)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

    user=db.relationship('User',back_populates='login_sessions')








