from flask import request,jsonify
from flask_socketio import emit,join_room
from flask_jwt_extended import decode_token
from ..models import ChatMessage,HandRaise,WhiteboardSession,User
from app import db,socketio
from datetime import datetime

@socketio.on('connect')
def handle_connect():
    """WebSocket连接建立"""

    try:
        token = request.args.get('token')
        if not token:
            return False

        token_data = decode_token(token)
        user_id = token_data.get('sub')
        user = User.query.get(user_id)

        if not user:
            return False

        # 将用户信息附加到 request（可替代为更安全的上下文管理）
        request.user_id = user_id
        request.username = user.username

        print(f'{request.username}已连接')
        return True

    except Exception as e:
        print('连接失败', str(e))
        return False

@socketio.on('join_live_class')
def handle_join_live_class(data):
    """加入直播课堂"""

    class_id=data.get('class_id')
    user_id=request.user_id

    room=f'live_class_{class_id}'
    join_room(room)

    # 通知其他用户
    emit(
        'user_joined',
        {
            'user_id':user_id,
            "username":request.username,
            'time':datetime.utcnow().isoformat()
        },
        room=room,
        include_self=False
    )
    print(f'用户{request.username}加入课堂{class_id}')

@socketio.on('send_chat_message')
def handle_send_chat_message(data):
    class_id=data.get('class_id')
    sender_id=request.user_id
    content=data.get('content')
    message_type=data.get('message_type','text')

    if not class_id or not content:
        # WebSocket 事件应使用 emit 反馈错误而非 HTTP 响应
        emit('error', {'message': '参数错误'})
        return

    chat_message = ChatMessage(
        live_class_id=class_id,
        sender_id=sender_id,
        content=content,
        message_type=message_type,
        timestamp=datetime.utcnow()
    )
    db.session.add(chat_message)
    db.session.commit()

    room=f'live_class_{class_id}'
    emit(
        'new_chat_message',
        {
            'id':chat_message.id,
            'live_class_id':class_id,
            'sender':request.username,
            'content':content,
            'time':chat_message.timestamp.isoformat() if chat_message.timestamp else None
        },
        room=room
    )

@socketio.on('hand_raise')
def handle_hand_raise(data):
    class_id=data.get('class_id')
    user_id=request.user_id

    hand_raise=HandRaise(
        live_class_id=class_id,
        student_id=user_id,
        timestamp=datetime.utcnow(),
    )

    db.session.add(hand_raise)
    db.session.commit()
    room=f'live_class_{class_id}'

    # 通知教师
    emit(
        'student_raise_hand',
        {
            'student_id':user_id,
            'student_name':request.username,
            'hand_raise_id': hand_raise.id,
            'timestamp': hand_raise.timestamp.isoformat()
        },
        room=room
    )

@socketio.on('whiteboard_draw')
def handle_whiteboard_draw(data):
    class_id=data.get('class_id')
    drawing_data=data.get('draw_data')

    # 保存白板内容
    whiteboard=WhiteboardSession.query.filter_by(live_class_id=class_id).first()
    if not whiteboard:
        whiteboard=WhiteboardSession(live_class_id=class_id,content={})
    
    # 更新白板内容
    whiteboard.content=drawing_data
    
    db.session.add(whiteboard)
    db.session.commit()

    # 广播白板更新
    room = f'live_class_{class_id}'
    emit('whiteboard_updated', {
        'data': drawing_data,
        'updated_by': request.username
    }, room=room, include_self=False)

    

