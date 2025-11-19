from app import db
from datetime import datetime



class Assignment(db.Model):
    __tablename__='assignments'

    id=db.Column(db.Integer,primary_key=True)
    lesson_id=db.Column(db.Integer,db.ForeignKey('lessons.id'))
    title=db.Column(db.String(200),nullable=False)
    description=db.Column(db.Text)
    type=db.Column(db.String(100),default='assignment') #assignment or exam
    deadline=db.Column(db.DateTime)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

    questions=db.relationship('Question',back_populates='assignment',cascade='all,delete-orphan')

class Question(db.Model):
    __tablename__='questions'

    id=db.Column(db.Integer,primary_key=True)
    assignment_id=db.Column(db.Integer,db.ForeignKey('assignments.id'))
    content=db.Column(db.Text,nullable=False)
    question_type=db.Column(db.String(100)) #single choice,multiple choice,short answer
    options=db.Column(db.JSON)
    correct_answer=db.Column(db.JSON)
    score=db.Column(db.Float)
    assignment=db.relationship('Assignment',back_populates='questions')

class Submission(db.Model):
    __tablename__='submissions'

    id=db.Column(db.Integer,primary_key=True)
    assignment_id=db.Column(db.Integer,db.ForeignKey('assignments.id'))
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'))
    answers=db.Column(db.JSON)
    score=db.Column(db.Float)
    submitted_at=db.Column(db.DateTime,default=datetime.utcnow)

    user=db.relationship('User',back_populates='submissions')
                      
class Notification(db.Model):
    __tablename__='notifications'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey('users.id'))
    title=db.Column(db.String(200))
    content=db.Column(db.Text)
    type=db.Column(db.String(100)) #assignment,course,live,system
    is_read=db.Column(db.Boolean,default=False)
    related_id=db.Column(db.Integer) #关联的业务id
    created_at=db.Column(db.DateTime,default=datetime.utcnow)

    user=db.relationship('User',back_populates='notifications')