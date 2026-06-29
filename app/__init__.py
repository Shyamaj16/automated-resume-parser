import os
from flask import Flask
from flask_migrate import Migrate
from celery import Celery
from app.database import db, login_manager, csrf, limiter

# Initialize Celery
def make_celery(app_name=__name__):
    broker = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    backend = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    return Celery(app_name, broker=broker, backend=backend)

celery_app = make_celery()

def create_app(config_class='config.Config'):
    app = Flask(__name__, 
                static_folder='../static', 
                template_folder='../templates')
    
    app.config.from_object(config_class)

    # Initialize Extensions
    db.init_app(app)
    Migrate(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'warning'

    # Configure Celery with Flask config
    celery_app.conf.update(app.config)
    
    # Context-aware Celery Task class
    class ContextTask(celery_app.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery_app.Task = ContextTask

    # Ensure Uploads Directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # User loader callback for Flask-Login
    from models.user import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints (imported inside to avoid circular dependencies)
    from routes.auth import auth_bp
    from routes.web import web_bp
    from routes.api import api_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)
    csrf.exempt(api_bp)

    # Expose custom context processors or filters
    @app.context_processor
    def utility_processor():
        def get_extension(filename):
            return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        return dict(get_extension=get_extension)

    return app
