认证方式
所有API请求需要在Header中携带JWT Token：

http
Authorization: Bearer <your_jwt_token>
Content-Type: application/json


🔐 认证接口

用户注册
http
POST /api/auth/register

请求体:
json
{
  "username": "student01",
  "email": "student@example.com",
  "password": "securepassword123"
}

响应:
json
{
  "code": 201,
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "username": "student01",
    "roles": ["student"],
    "created_at": "2025-01-15T10:30:00Z"
  }
}

用户登录
http
POST /api/auth/login

请求体:
json
{
  "username": "student01",
  "password": "securepassword123"
}

响应:
json
{
  "code": 200,
  "message": "Login successfully",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": 1,
    "username": "student01",
    "roles": ["student"],
    "avatar": null
  }
}


📚 课程管理接口

获取课程列表
http
GET /api/courses?page=1&category_id=1&level=beginner

响应:
json
{
  "courses": [
    {
      "id": 1,
      "title": "Python编程入门",
      "subtitle": "从零开始学习Python",
      "description": "完整的Python编程课程...",
      "price": 0.0,
      "level": "beginner",
      "student_count": 150,
      "rating": 4.5,
      "cover_image": "/images/python-course.jpg",
      "teacher_id": 2,
      "category": "编程",
      "tags": ["Python", "编程", "入门"]
    }
  ],
  "total": 45,
  "pages": 3
}

创建课程 (教师/管理员)
http
POST /api/courses

请求体:
json
{
  "title": "Flask高级开发",
  "subtitle": "构建企业级Flask应用",
  "description": "深入学习Flask框架...",
  "price": 199.00,
  "level": "advanced",
  "category_id": 1,
  "tag_ids": [1, 2, 3]
}


🎯 学习进度接口

加入课程
http
POST /api/progress/enroll/1

响应:
json
{
  "code": 201,
  "message": "选课成功"
}

更新学习进度
http
POST /api/progress/lesson/123

请求体:
json
{
  "last_position": 125,
  "watch_time": 300
}

响应:
json
{
  "id": 456,
  "enrollment_id": 1,
  "lesson_id": 123,
  "progress": 45.8,
  "last_position": 125,
  "watch_time": 1800,
  "completed": false
}


🎥 实时课堂接口

加入直播课堂 (WebSocket)
javascript
// 客户端代码示例
const socket = io('http://your-server.com', {
  query: {
    token: 'your_jwt_token'
  }
});

// 加入课堂
socket.emit('join_live_class', {
  class_id: 1
});

// 发送聊天消息
socket.emit('send_chat_message', {
  class_id: 1,
  content: '老师好！',
  message_type: 'text'
});

// 举手功能
socket.emit('hand_raise', {
  class_id: 1
});

// 接收消息
socket.on('new_chat_message', (data) => {
  console.log('新消息:', data);
});

socket.on('student_raise_hand', (data) => {
  console.log('学生举手:', data);
});


📊 数据分析接口

获取学习报告
http
GET /api/analytics/learning-report/1

响应:
json
{
  "course_progress": 65.5,
  "total_lessons": 20,
  "completed_lessons": 13,
  "total_study_minutes": 450,
  "time_distribution": [
    {
      "date": "2025-01-15",
      "watch_time": 120
    },
    {
      "date": "2025-01-16", 
      "watch_time": 90
    }
  ],
  "recommendations": [
    "学习频率可以适当增加，建议每周学习3次以上以保持知识连贯性。"
  ]
}


🔍 搜索接口

搜索课程
http
GET /api/search/courses?q=Python&category=编程&level=beginner&page=1

响应:
json
{
  "query": "Python",
  "total": 15,
  "courses": [
    {
      "id": 1,
      "title": "Python编程入门",
      "subtitle": "从零开始学习Python",
      "description": "完整的Python编程课程...",
      "highlight": {
        "title": ["<em>Python</em>编程入门"],
        "description": ["完整的<em>Python</em>编程课程..."]
      }
    }
  ],
  "page": 1,
  "per_page": 20
}


📁 文件上传接口

上传文件
http
POST /api/media/upload
Content-Type: multipart/form-data

表单数据:

file: 文件数据

响应:
json
{
  "message": "文件上传成功，转码任务已启动",
  "media_id": 123,
  "task_id": 456,
  "file_url": "/education-platform/abc123.mp4"
}


🛠 系统管理接口

获取系统状态
http
GET /api/monitor/system_status

响应:
json
{
  "system": {
    "cpu_percent": 25.5,
    "memory_percent": 45.2,
    "disk_percent": 60.1,
    "uptime": 86400
  },
  "services": {
    "db_status": "正常",
    "redis_status": "正常"
  },
  "timestamp": "2025-01-15T10:30:00Z"
}