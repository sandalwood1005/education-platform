from flask import Blueprint,request,jsonify
from flask_jwt_extended import jwt_required,get_jwt_identity
from app import db
from ..models import Assignment,Submission
from datetime import datetime

assignment_bp=Blueprint('assignment',__name__,url_prefix='/api/assignments')

@assignment_bp.route('/lesson/<int:lesson_id>',methods=['GET'])
@jwt_required()
def get_assignment(lesson_id):
    """获取课时的作业"""
    assignments=Assignment.query.filter_by(lesson_id=lesson_id).all()
    if not assignments:
        return jsonify({'message':'未找到作业'}),404
    
    assignments=[{
        'id':assignment.id,
        'title':assignment.title,
        'description':assignment.description,
        'deadline':assignment.deadline.isoformat() if assignment.deadline else None,
        'questions':[{
            'id':q.id,
            'content':q.content,
            'correct_answer':q.correct_answer,
            'options':q.options,
            'question_type':q.question_type,
            'score':q.score,
        }for q in assignment.questions]
    }for assignment in assignments]

    return jsonify(assignments),200

@assignment_bp.route('/<int:assignment_id>/submit',methods=['POST'])
@jwt_required()
def submit_assignment(assignment_id):
    """提交作业/考试答案"""
    data=request.json
    current_user_id=get_jwt_identity()
    assignment=Assignment.query.get_or_404(assignment_id)
    existing=Submission.query.filter_by(
        assignment_id=assignment_id,
        user_id=current_user_id
    ).first()

    if existing:
        return jsonify({'message':'作业已提交'}),400
    
    score=0 #学生得分
    total_score=sum(q.score for q in assignment.questions) #卷面总分

    for question in assignment.questions:
        user_answer=data.get('answers',{}).get(str(question.id))
        if user_answer and user_answer==question.correct_answer:
            score+=question.score

    submission=Submission(
        assignment_id=assignment_id,
        user_id=current_user_id,
        answers=data.get('answers',{}),
        score=score,
        submitted_at=datetime.utcnow()
    )
    db.session.add(submission)
    db.session.commit()
    return jsonify({
        'message':'作业提交成功',
        'score':score,
        'total_score':total_score,
        'percentage':round((score/total_score)*100,2) if total_score>0 else 0
    })
    

"""可以完善的地方
1.得分不一定按照问题的分数来计算，可以按照教师的打分来计算
"""





    