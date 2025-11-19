from celery import Celery
from flask import Flask
import os
from moviepy.editor import VideoFileClip
import boto3
from botocore.client import Config
from app import create_app,db
from .models import MediaFile,VideoTranscodeTask
from datetime import datetime

def make_celery(app):
    """创建celery应用"""

    app=app or create_app()

    celery=Celery(
        app.import_name,
        backend=app.config['CELERY_RESULT_BACKEND'],
        broker=app.config['CELERY_BROKER_URL']
    )
    celery.conf.update(app.config)

    class ContextTask(celery.Task):
        def __call__(self,*args,**kwargs):
            with app.app_context():
                return self.run(*args,**kwargs)
            
    celery.Task=ContextTask

    return celery

## 不要在此处直接创建 celery 对象，需在主程序中传入 app 实例后再创建
# celery = make_celery(app)  # 正确用法：在主程序初始化时调用


# 任务函数定义为普通函数
def transcode_video_task(self, media_file_id, task_id):
    app = self.app if hasattr(self, 'app') else None
    with app.app_context():
        try:
            media_file = MediaFile.query.get(media_file_id)
            task = VideoTranscodeTask.query.get(task_id)

            if not media_file or not task:
                return {'error': '文件或任务不存在'}

            task.status = 'processing'
            db.session.commit()

            input_path = f'/tmp/{media_file.file_name}'
            minio_client = app.config['MINIO_CLIENT']

            output_formats = {
                '360p': {'height': 360, 'bitrate': '500k'},
                '480p': {'height': 480, 'bitrate': '800k'},
                '720p': {'height': 720, 'bitrate': '1500k'},
                '1080p': {'height': 1080, 'bitrate': '2000k'}
            }

            result_urls = {}

            for quality, config in output_formats.items():
                output_name = f'{media_file.id}_{quality}.mp4'
                output_path = f'/tmp/{output_name}'

                video = VideoFileClip(input_path)
                video_resized = video.resize(height=config['height'])
                video_resized.write_videofile(
                    output_path,
                    bitrate=config['bitrate'],
                    audio_codec='aac'
                )

                bucket_name = app.config['BUCKET_NAME']
                minio_client.fput_object(bucket_name, output_name, output_path)

                result_urls[quality] = f'/{bucket_name}/{output_name}'

                os.remove(output_path)

            task.status = 'completed'
            task.result_urls = result_urls
            task.completed_at = datetime.utcnow()
            db.session.commit()

            return {'status': 'success', 'result_urls': result_urls}

        except Exception as e:
            if task:
                task.status = 'failed'
                db.session.commit()
            return {'status': 'failed', 'error': str(e)}

def update_search_index(self):
    app = self.app if hasattr(self, 'app') else None
    with app.app_context():
        from .models import Course, Lesson
        from app import es_client

        courses = Course.query.filter_by(status='published').all()
        for course in courses:
            course_doc = {
                'id': course.id,
                'title': course.title,
                'subtitle': course.subtitle,
                'description': course.description,
                'category': course.category.name if course.category else '',
                'level': course.level,
                'rating': course.rating,
                'student_count': course.student_count,
                'tags': [tag.name for tag in course.tags],
                'created_date': course.created_date
            }

            es_client.index(index='courses', id=course.id, body=course_doc)

        lessons = Lesson.query.filter_by(is_published=True).all()
        for lesson in lessons:
            lesson_doc = {
                'id': lesson.id,
                'title': lesson.title,
                'content': lesson.content,
                'lesson_type': lesson.lesson_type.value,
                'course_id': lesson.chapter.course_id,
                'chapter_id': lesson.chapter_id,
                'search_index': lesson.search_index
            }
            es_client.index(index='lessons', id=lesson.id, body=lesson_doc)

        return {'status': 'success', 'indexed_courses': len(courses), 'indexed_lessons': len(lessons)}

def cleanup_expired_files(self):
    app = self.app if hasattr(self, 'app') else None
    with app.app_context():
        from .models import LoginSession
        from datetime import datetime, timedelta

        expiration_time = datetime.utcnow() - timedelta(days=30)
        expire_sessions = LoginSession.query.filter(LoginSession.created_at < expiration_time).delete()
        db.session.commit()

        return {'status': 'success', 'deleted_sessions': expire_sessions}

# 提供初始化方法
def init_celery(app):
    celery = make_celery(app)
    # 注册任务
    celery.task(bind=True)(transcode_video_task)
    celery.task(update_search_index)
    celery.task(cleanup_expired_files)
    return celery




