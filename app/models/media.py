from app import db
from datetime import datetime


class MediaFile(db.Model):

    __tablename__='media_files'

    id=db.Column(db.Integer,primary_key=True)
    file_name=db.Column(db.String(100))
    file_type=db.Column(db.String(100))
    file_url=db.Column(db.String(500))
    uploaded_at=db.Column(db.DateTime,default=datetime.utcnow)

    uploader_id=db.Column(db.Integer,db.ForeignKey('users.id'))
    uploader=db.relationship('User',back_populates='uploaded_files')
    transcoding_tasks=db.relationship('VideoTranscodeTask',back_populates='media')


class VideoTranscodeTask(db.Model):
    __tablename__='video_transcode_tasks'

    id=db.Column(db.Integer,primary_key=True)
    media_id=db.Column(db.Integer,db.ForeignKey('media_files.id'))
    status=db.Column(db.String(100),default='pending')
    result_urls=db.Column(db.JSON) # 存储多个转码结果
    created_at=db.Column(db.DateTime,default=datetime.utcnow)
    completed_at=db.Column(db.DateTime)

    media=db.relationship('MediaFile',back_populates='transcoding_tasks')