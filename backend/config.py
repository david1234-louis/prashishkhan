import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your_secret_key_here'  # For sessions and JWT
    SQLALCHEMY_DATABASE_URI = 'mysql+mysqlconnector://root:123456@localhost/prashiskshan'  # Adjust for your MySQL setup
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = False  # Disable CSRF for simplicity (enable in production)