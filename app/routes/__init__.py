from .admin import admin_bp
from .analytics import analytics_bp
from .assignment import assignment_bp
from .cache import cache_bp
from .course import course_bp
from .chapter import chapter_bp
from .learning_progress import progress_bp
from .live import live_bp
from .user import auth_bp
from .media import media_bp
from .monitor import monitor_bp
from .search import search_bp

blueprints = [
    admin_bp,
    analytics_bp,
    assignment_bp,
    cache_bp,
    course_bp,
    chapter_bp,
    progress_bp,
    live_bp,
    auth_bp,
    media_bp,
    monitor_bp,
    search_bp
]

def register_blueprints(app):
    for bp in blueprints:
        app.register_blueprint(bp)

__all__=[register_blueprints,
         admin_bp,
         analytics_bp,
         assignment_bp,
         cache_bp,
         course_bp,
         chapter_bp,
         progress_bp,
         live_bp,
         auth_bp,
         media_bp,
         monitor_bp,
         search_bp
         ]