import os

class Config:
    # Core Flask configurations
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-12345')
    
    # Upload configurations
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads'))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB limit
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}

    # Database configurations - fallback to SQLite if PostgreSQL not specified
    db_user = os.environ.get('POSTGRES_USER', 'postgres')
    db_pass = os.environ.get('POSTGRES_PASSWORD', 'postgres')
    db_host = os.environ.get('POSTGRES_HOST', 'localhost')
    db_port = os.environ.get('POSTGRES_PORT', '5432')
    db_name = os.environ.get('POSTGRES_DB', 'resume_parser')
    
    default_db_url = f'postgresql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', default_db_url)
    
    # Enable SQLite fallback if PostgreSQL database is not reachable or if DATABASE_URL defaults to sqlite
    if not os.environ.get('DATABASE_URL') and not os.environ.get('POSTGRES_HOST'):
        SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(os.path.dirname(os.path.abspath(__file__)), 'resume_parser.db')
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Celery configurations
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    
    # If no CELERY_BROKER_URL is specified or in local fallback, we can disable celery
    USE_CELERY = os.environ.get('USE_CELERY', 'True').lower() == 'true' and os.environ.get('CELERY_BROKER_URL') is not None
