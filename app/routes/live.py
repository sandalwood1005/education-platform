from app import db
from flask import jsonify,Blueprint
from ..models import LiveClass,ChatMessage,HandRaise
from datetime import datetime
from flask_jwt_extended import jwt_required,get_jwt_identity

live_bp=Blueprint('live',__name__,url_prefix='/api/live')

@live_bp.route('/course/<int:course_id>/classes',methods=['POST'])
@jwt_required()
def get_live_classes(course_id):
    """获取课程直播列表"""

    classes=LiveClass.query.filter_by(course_id=course_id).order_by(LiveClass.start_time.desc()).all()

    return jsonify([{
        'id':cla.id,
        'start_time':cla.start_time.isoformat(),
        'end_time':cla.end_time.isoformat(),
        'is_active':cla.is_active,
        'teacher':cla.teacher.username
    }for cla in classes]),200

@live_bp.route('/class/<int:live_class_id>/messages',methods=['GET'])
@jwt_required()
def get_chat_messages(live_class_id):
    """获取直播间聊天信息"""
    messages=ChatMessage.query.filter_by(live_class_id=live_class_id).order_by(ChatMessage.timestamp.asc()).all()

    return jsonify([{
        'id':msg.id,
        'content':msg.content,
        'timestamp':msg.timestamp.isoformat(),
        'sender':msg.sender.username,
        'message_type':msg.message_type
    }for msg in messages]),200

@live_bp.route('/class/<int:live_class_id>/hand_raise',methods=['GET'])
@jwt_required()
def get_hand_raises(live_class_id):
    """获取直播间举手信息"""
    handraises=HandRaise.query.filter_by(live_class_id=live_class_id).order_by(HandRaise.timestamp.asc()).all()

    return jsonify([{
        'id':hand.id,
        'is_handled':hand.is_handled,
        'timestamp':hand.timestamp.isoformat(),
        'student':hand.student.username
    }for hand in handraises]),200

@live_bp.route('/class/<int:live_class_id>/hand_raise',methods=['POST'])
@jwt_required()
def raise_hand(live_class_id):
    """举手"""
    current_user_id=get_jwt_identity()
    hand_raise = HandRaise(
        live_class_id=live_class_id,
        student_id=current_user_id,
        timestamp=datetime.utcnow()
    )
    
    db.session.add(hand_raise)
    db.session.commit()
    
    return jsonify({'message': '举手成功', 'hand_raise_id': hand_raise.id}), 201