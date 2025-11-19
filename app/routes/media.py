from flask import jsonify,Blueprint,request
from app import db,minio_client
from flask_jwt_extended import jwt_required,get_jwt_identity
from ..models import MediaFile,VideoTranscodeTask
from werkzeug.utils import secure_filename
from ..celery_app import transcode_video_task
from datetime import datetime
import uuid
import os



media_bp=Blueprint('media',__name__,url_prefix='/api/media')

ALLOWED_EXTENSIONS={'mp4', 'avi', 'mov', 'mkv', 'pdf', 'doc', 'docx', 'ppt', 'pptx'}
IMAGE_EXTENSIONS={'jpg', 'jpeg', 'png', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1] in {**ALLOWED_EXTENSIONS,**IMAGE_EXTENSIONS}

@media_bp.route('/upload',methods=['POST'])
@jwt_required()
def upload_file():
    """上传文件"""

    current_user_id=get_jwt_identity()

    if 'file' not in request.files:
        return jsonify({'error':'No file part'}),404
    
    file=request.files['file']
    
    if file.filename=='':
        return jsonify({'message':'未选择文件'})
    
    if file and allowed_file(file.filename):

        # 生成唯一的文件名
        file_extension=file.filename.rsplit('.',1)[1].lower()
        unique_filename=f'{uuid.uuid4}.{file_extension}'
        temp_path=f'/tmp/{unique_filename}'

        # 保存到服务器临时目录
        try:
            os.makedirs(os.path.dirname(temp_path),exist_ok=True)
            file.save(temp_path)
            # 保存到数据库
            media_file=MediaFile(
                file_name=unique_filename,
                file_type=file_extension,
                file_url=f'/education-platform/{unique_filename}',
                uploaded_at=datetime.utcnow(),
                uploader_id=current_user_id
                )
            db.session.add(media_file)
            db.session.commit()

            # 如果文件是视频，开启转码任务
            if file_extension in ALLOWED_EXTENSIONS['mp4','avi','mov','mkv']:
                transcode_task=VideoTranscodeTask(media_id=media_file.id)
                db.session.add(transcode_task)
                db.session.commit()  #这只是在数据库保存了有转码任务这个数据，并没有触发celery任务

                transcode_video_task.delay(media_file.id,transcode_task.id) #这才触发celery任务,执行到这一步，不用等这一步完成之后再执行下面的return语句。当这一步一开始，就可以执行下面的return语句了。
            

                return jsonify({
                    'message':'文件上传成功，转码任务已启动',
                    'media_id':media_file.id,
                    'task_id':transcode_task.id,
                    'file_url':media_file.file_url
                }),201
            return jsonify({
                'message':'文件上传成功',
                'media_id':media_file.id,
                'file_url':media_file.file_url
            }),201
        except Exception as e:
            return jsonify({'error':f'文件上传失败:str(e)'}),500
        
    return jsonify({'error':'文件格式错误'}),400

@media_bp.route('/transcode_status/<int:task_id>',methods=['GET'])
@jwt_required()
def get_transcode_status(task_id):

    """获取转码任务的状态"""
    
    task=VideoTranscodeTask.query.get_or_404(task_id)
    return jsonify({
        'task_id':task.id,
        'status':task.status,
        'result_urls':task.result_urls,
        'created_at':task.created_at,
        'completed_at':task.complated_at.isoformat() if task.completed_at else None
    })

