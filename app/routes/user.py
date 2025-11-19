from flask import Blueprint,request,jsonify
from flask_jwt_extended import jwt_required,get_jwt_identity,create_access_token
from ..models import User,LoginSession,UserProfile,Role
from app import db
from datetime import datetime,timedelta

auth_bp=Blueprint('auth',__name__,url_prefix='/api/auth')

@auth_bp.route('/register',methods=['POST'])
def register():
    """用户注册"""

    data=request.json

    if not data or 'username' not in data or 'email' not in data:
        return jsonify({'message':'Missing username or email'}),400
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'message':'Email already exists'})
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'message':'username already exists'})
    
    user=User(
        email=data['email'],
        username=data['username'],
        is_active=True
    )
    user.set_password(data['password'])
    if not user.check_password(data['password']):
        return jsonify({'message':'password does not match'})
    
    db.session.add(user)
    db.session.commit()

    # 在注册时自动创建用户资料
    profile=UserProfile(user_id=user.id)
    db.session.add(profile)
    db.session.commit()
    
    return jsonify({
        'message':'User registered successfully',
        'user':user.to_dict()
    }),201

@auth_bp.route('/login',methods=['POST'])
def login():
    """用户登录"""

    data=request.json

    if not data or 'username' not in data or 'email' not in data:
        return jsonify({'message':'Missing username or email'}),400
    
    user=User.query.filter_by(username=data['username']).first()

    if not user or not user.check_password(data['password']):
        return jsonify({'message':'Invalid username or password'}),401
    else:
        access_token=create_access_token(identity=str(user.id))
        session=LoginSession(
            user_id=user.id,
            token=access_token,
            expires_at=datetime.utcnow()+timedelta(days=7),
            user_agent=request.headers.get('User-Agent'),
            ip_address=request.remote_addr
        )    
        
        db.session.add(session)
        db.session.commit()
        return jsonify({
            'message':'Login successfully',
            'token':access_token,
            'user':user.to_dict()
        }),200

@auth_bp.route('/logout',methods=['POST','GET'])
@jwt_required()
def logout():
    """用户登出"""
    current_user_id=get_jwt_identity()
    session=LoginSession.query.filter_by(
        user_id=current_user_id,
        token=request.headers.get('Authorization').split()[1]
    ).first()

    if session:{
      "message": "User or profile not found"
    }
    session.is_active=False
    db.session.commit()
    return jsonify({'message':'Logout successfully'}),200

@auth_bp.route('/delete_account',methods=['DELETE'])
@jwt_required()
def delete_account():
    """删除用户账户"""
    current_user_id=get_jwt_identity()
    user=User.query.filter_by(id=current_user_id).first()
    profile=UserProfile.query.filter_by(user_id=current_user_id).first()
    if not user or not profile:
        return jsonify({'message':'user or profile not found'}),404
    db.session.delete(profile)
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message':'Account deleted successfully'}),200

@auth_bp.route('/refresh',methods=['POST'])
@jwt_required(refresh=True)
def refresh_token():
    """刷新token"""

    current_user_id=get_jwt_identity()
    new_token=create_access_token(identity=current_user_id)
    return jsonify({'token':new_token})

@auth_bp.route('/profile/<int:user_id>',methods=['GET'])
@jwt_required()
def get_profile(user_id):
    """获取用户资料"""

    user=User.query.filter_by(id=user_id).first()
    profile=UserProfile.query.filter_by(user_id=user_id).first()
    if not user:
        return jsonify({'message':'user not found'}),404
    
    if not profile:
        profile=UserProfile(user_id=user_id)
        db.session.add(profile)
        db.session.commit()
    return jsonify({
        'user':user.to_dict(),
        'profile':profile.to_dict()
    }),200

@auth_bp.route('/profile',methods=['POST'])
@jwt_required()
def update_profile():
    """更新用户资料"""

    current_user_id=get_jwt_identity()
    data=request.json

    user = User.query.filter_by(id=int(current_user_id)).first()
    user1 = UserProfile.query.filter_by(user_id=int(current_user_id)).first()
    if not user or not user1:
        return jsonify({'message': 'User or profile not found'}), 404

    if "roles" in data:
        new_roles = [Role.query.filter_by(name=role_name).first() for role_name in data['roles']]
        user.roles.clear()
        user.roles.extend([r for r in new_roles if r])

    if 'username' in data:
        user.username = data['username']
    if 'email' in data:
        user.email = data['email']
    if 'password' in data:
        user.set_password(data['password'])
    if 'avatar' in data:
        user.avatar = data['avatar']
    if 'bio' in data:
        user.bio = data['bio']

    # UserProfile字段
    for field in ['major', 'school', 'teaching_experience', 'expertise', 'grade', 'gender', 'birth_date', 'address', 'title']:
        if field in data:
            setattr(user1, field, data[field])

    db.session.commit()
    return jsonify({
        'message': 'Profile updated successfully',
        'user': user.to_dict(),
        'profile': user1.to_dict()
    }), 200






