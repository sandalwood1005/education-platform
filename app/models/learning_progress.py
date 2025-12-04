from app import db
from datetime import datetime
from datetime import date
"""
学习进度与统计模型

包含：
- Enrollment: 学生选课记录(课程层)
- LearningProgress: 单个课时的进度(lesson 层，支持断点续看)
- WatchSession: 观看/学习会话(粒度行为记录，用于时长统计与分析)
- LearningRecord: 每日汇总(用于报表与可视化)
- LearningEvent: 可扩展的行为事件日志(play/pause/submit/join_live 等)
"""


class Enrollment(db.Model):
    __tablename__='enrollments' #学生选课

    id=db.Column(db.Integer,primary_key=True)
    enrolled_at=db.Column(db.DateTime,default=datetime.utcnow)
    last_accessed=db.Column(db.DateTime)
    completed_at=db.Column(db.DateTime)
    

    # 汇总字段（冗余以便快速查询/排行榜）
    overall_progress=db.Column(db.Float,default=0.0)#总体进度0-100
    final_score=db.Column(db.Float) #课程最终成绩
    certificate_url=db.Column(db.String(500)) #结业证书
    completed=db.Column(db.Boolean,default=False)
    


    # 关系
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    user=db.relationship('User',back_populates='enrollments')
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'),nullable=False)
    course=db.relationship('Course',back_populates='enrollments')
    learning_progress=db.relationship('LearningProgress',backref='enrollment',cascade='all,delete-orphan')
    __table_args__=(
        db.UniqueConstraint('user_id','course_id',name='unique_user_course'),
        db.Index('ix_enrollment_user_course','user_id','course_id')
    ) #确保一个用户只能选一次课程

    __table_args__=(
        db.CheckConstraint('overall_progress>=0 AND overall_progress<=100',name='check_progress_range')
    )

    def recalc_overall_progress(self):
        """
        计算该 enrollment 的总体进度（基于 lesson 完成度/时长权重）
        - 简单实现：按 lesson 数量平均
        - 复杂实现（可在 service 层实现）：按课时时长加权
        """

        progresses=self.learning_progress
        if not progresses:
            self.overall_progress=0.0
            return self.overall_progress
        
        total=0
        count=0
        for p in progresses:
            total+=p.progress
            count+=1
        self.overall_progress=round((total/count)if count else 0.0,2)
        self.completed=(self.overall_progress>=100.0)
        if self.completed and not self.completed_at:
            self.completed_at=datetime.utcnow()
        return self.overall_progress
    
    def to_dict(self):
        return{
            'id':self.id,
            'user_id':self.user_id,
            'course_id':self.course_id,
            'enrolled_at':self.enrolled_at.isoformat() if self.enrolled_at else None,
            'overall_progress':self.overall_progress,
            'completed':self.completed,
            'final_score':self.final_score,
            'certificate_url':self.certificate_url
        }

class LearningProgress(db.Model):
    """单个课时的进度(lesson 层，支持断点续看)"""

    __tablename__='learning_progress'
        
    id=db.Column(db.Integer,primary_key=True)
    completed=db.Column(db.Boolean,default=False)
    
    # 关系
    enrollment_id=db.Column(db.Integer,db.ForeignKey('enrollments.id'),nullable=False)
    lesson_id=db.Column(db.Integer,db.ForeignKey('lessons.id'),nullable=False)

    # 断点续看/进度
    progress=db.Column(db.Float,default=0.0) #视频播放进度0-100
    last_position=db.Column(db.Integer,default=0)
    watch_time=db.Column(db.Integer,default=0)

    # 时间记录
    started_at=db.Column(db.DateTime,default=datetime.utcnow)
    completed_at=db.Column(db.DateTime)
    updated_at=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)

    

    __table_args__=(
        db.UniqueConstraint('enrollment_id','lesson_id',name='unique_enrollment_lesson'),
        db.Index('ix_lp_enrollment_lesson','enrollment_id','lesson_id')
    )
    
    def update_position(self,last_position_seconds:int,delta_watch_seconds:int,lesson_duration_seconds:int):
        """
        更新断点/进度
        - last_position_seconds: 上报的最新播放位置（秒）
        - delta_watch_seconds: 本次观看产生的新增时长（秒），用于累加 watch_time
        - lesson_duration_seconds: 可选，若提供则用于计算 progress 百分比并判断完成
        返回：当前 progress (float)
        """

        # 增加观看时长
        if delta_watch_seconds and delta_watch_seconds>0:
            if self.watch_time is None:
                self.watch_time=0      
            self.watch_time+=int(delta_watch_seconds)

        # 更新最后位置
        self.last_position=int(last_position_seconds) or self.last_position

        # 计算进度
        if lesson_duration_seconds and lesson_duration_seconds>0:
            prog=min(100.0,round((self.last_position/lesson_duration_seconds)*100.0,2))
            self.progress=prog

            if prog>=99.0: #容错阈值，视为完成
                self.completed=True
                self.completed_at=self.completed_at or datetime.utcnow()
            
        else:
            pass

        self.updated_at=datetime.utcnow()
        return self.progress
    
    def mark_completed(self):
        self.progress=100.0
        self.completed=True
        self.completed_at=datetime.utcnow()
        self.updated_at=datetime.utcnow()

    def to_dict(self):
        return{
            'id':self.id,
            'enrollment_id':self.enrollment_id,
            'lesson_id':self.lesson_id,
            'progress':self.progress,
            'last_position':self.last_position,
            'watch_time':self.watch_time,
            'completed':self.completed,
            'started_at':self.started_at.isoformat() if self.started_at else None,
            'updated_at':self.updated_at.isoformat() if self.updated_at else None,
            'completed_at':self.completed_at.isoformat() if self.completed_at else None
        }
    


class WatchSession(db.Model):
    """WatchSession: 观看/学习会话（行为级别的原始记录）"""

    __tablename__='watch_sessions'

    id=db.Column(db.Integer,primary_key=True)
    lesson_id=db.Column(db.Integer,db.ForeignKey('lessons.id'),nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'),nullable=False)
    started_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    ended_at=db.Column(db.DateTime)
    duration=db.Column(db.Integer,default=0)
    device=db.Column(db.String(200)) #可选：device info /client
    ip_address=db.Column(db.String(100))
    meta=db.Column(db.JSON)

    user=db.relationship('User',back_populates='watch_sessions')
    lesson=db.relationship('Lesson',back_populates='watch_sessions')
    course=db.relationship('Course',back_populates='watch_sessions')

    def end(self,ended_at:datetime = None):
        self.ended_at=ended_at or datetime.utcnow()
        # 计算时长（秒）
        try:
            delta = (self.ended_at - self.started_at)
            self.duration = int(delta.total_seconds()) if hasattr(delta, 'total_seconds') else 0
        except Exception:
            self.duration = 0
        return self.duration
    
    def to_dict(self):
        return {
            'id':self.id,
            'lesson_id':self.lesson_id,
            'user_id':self.user_id,
            'started_at':self.started_at.isoformat() if self.started_at else None,
            'ended_at':self.ended_at.isoformat() if self.ended_at else None,
            'duration':self.duration,
            'device':self.device,
            'ip_address':self.ip_address
        }
    

class LearningRecord(db.Model):
    """ LearningRecord: 日/周/自定义周期的聚合数据（用于分析/报表）"""
    __tablename__='learning_records'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'))
    date=db.Column(db.Date,default=date.today,index=True)

    watch_time=db.Column(db.Integer,default=0)
    completed_lessons=db.Column(db.Integer,default=0)
    total_lessons=db.Column(db.Integer,default=0)
    avg_score=db.Column(db.Float)

    user=db.relationship('User',back_populates='learning_records')
    course=db.relationship('Course',back_populates='learning_records')

    __table_args__=(
        db.UniqueConstraint('user_id','course_id','date',name='uq_user_course_date'),
        db.Index('ix_learningrecord_user_course_date','user_id','course_id','date')
    )

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'course_id': self.course_id,
            'date': self.date.isoformat() if self.date else None,
            'watch_time': self.watch_time,
            'completed_lessons': self.completed_lessons,
            'total_lessons': self.total_lessons,
            'avg_score': self.avg_score
        }
    
class LearningEvent(db.Model):
    """ 学习行为事件表（用于记录播放、暂停、提交等行为）"""
    __tablename__='learning_events'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'))
    lesson_id=db.Column(db.Integer,db.ForeignKey('lessons.id'))

    event_type=db.Column(db.String(50),nullable=False)
    timestamp=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    meta=db.Column(db.JSON)

    user=db.relationship('User',back_populates='learning_events')

    __table_args__ = (
        db.Index('ix_learningevent_user_time', 'user_id', 'timestamp'),
    )

    def to_dict(self):
        return {
            'id':self.id,
            'user_id':self.user_id,
            'course_id':self.course_id,
            'lesson_id':self.lesson_id,
            'event_type':self.event_type,
            'timestamp':self.timestamp.isoformat(),
            'meta':self.meta
        }
    

class LearningReport(db.Model):
    __tablename__='learning_reports'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'))
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'))
    report_type=db.Column(db.String(50)) #weekly,monthly,course_completion
    generated_at=db.Column(db.DateTime,default=datetime.utcnow)
    data=db.Column(db.JSON) #存储分析数据
    insights=db.Column(db.Text) #学习建议和洞察

    user=db.relationship('User',back_populates='learning_reports')
    course=db.relationship('Course',back_populates='learning_reports')