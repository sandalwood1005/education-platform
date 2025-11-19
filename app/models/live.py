from app import db
from datetime import datetime



class LiveClass(db.Model):
    __tablename__='live_classes'

    id=db.Column(db.Integer,primary_key=True)
    course_id=db.Column(db.Integer,db.ForeignKey('courses.id'))
    teacher_id=db.Column(db.Integer,db.ForeignKey('users.id'))
    start_time=db.Column(db.DateTime,default=datetime.utcnow)
    end_time=db.Column(db.DateTime)
    is_active=db.Column(db.Boolean,default=False)

    course=db.relationship('Course',back_populates='live_classes')
    teacher=db.relationship('User',back_populates='live_classes')
    messages=db.relationship('ChatMessage',back_populates='live_class',cascade='all,delete-orphan')
    hand_raises=db.relationship('HandRaise',back_populates='live_class',cascade='all,delete-orphan')
    whiteboard_sessions=db.relationship('WhiteboardSession',back_populates='live_class',cascade='all,delete-orphan')
    
class ChatMessage(db.Model):
    __tablename__='chat_messages'

    id=db.Column(db.Integer,primary_key=True)
    live_class_id=db.Column(db.Integer,db.ForeignKey('live_classes.id'))
    sender_id=db.Column(db.Integer,db.ForeignKey('users.id'))
    content=db.Column(db.Text)
    message_type=db.Column(db.String(50))
    timestamp=db.Column(db.DateTime,default=datetime.utcnow)

    sender=db.relationship('User',back_populates='chat_messages')
    live_class=db.relationship('LiveClass',back_populates='messages')

class HandRaise(db.Model):
    __tablename__='hand_raises'

    id=db.Column(db.Integer,primary_key=True)
    live_class_id=db.Column(db.Integer,db.ForeignKey('live_classes.id'))
    student_id=db.Column(db.Integer,db.ForeignKey('users.id'))
    timestamp=db.Column(db.DateTime,default=datetime.utcnow)
    is_handled=db.Column(db.Boolean,default=False)

    student=db.relationship('User',back_populates='hand_raises')
    live_class=db.relationship('LiveClass',back_populates='hand_raises')

class WhiteboardSession(db.Model):
    __tablename__='whiteboard_sessions'

    id=db.Column(db.Integer,primary_key=True)
    live_class_id=db.Column(db.Integer,db.ForeignKey('live_classes.id'))
    content=db.Column(db.Text)
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
    created_by=db.Column(db.Integer,db.ForeignKey('users.id'))

    live_class=db.relationship('LiveClass',back_populates='whiteboard_sessions')
    creator=db.relationship('User',back_populates='whiteboard_sessions')


