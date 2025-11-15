from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(db.Model, UserMixin):
    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(255), nullable=False)
    username = db.Column(db.String(255), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # e.g., 'student', 'faculty', 'industry', 'admin'

    def get_id(self):
        return str(self.user_id)

class Internship(db.Model):
    internship_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    company = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(255))
    duration = db.Column(db.String(255))
    posted_by = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)

class Application(db.Model):
    application_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    internship_id = db.Column(db.Integer, db.ForeignKey('internship.internship_id'), nullable=False)
    status = db.Column(db.String(50), default='pending')

class Certificate(db.Model):
    certificate_id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('application.application_id'), nullable=False)
    issued_by = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    verification_code = db.Column(db.String(255), unique=True, nullable=False)
    blockchain_hash = db.Column(db.String(255))
    details = db.Column(db.Text)

class LogbookEntry(db.Model):
    entry_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    internship_id = db.Column(db.Integer, db.ForeignKey('internship.internship_id'), nullable=False)
    entry_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=False)

class SkillModule(db.Model):
    module_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)

class UserProgress(db.Model):
    progress_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    module_id = db.Column(db.Integer, db.ForeignKey('skill_module.module_id'), nullable=False)
    progress = db.Column(db.Float, default=0.0)

class SystemLog(db.Model):
    log_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    action = db.Column(db.String(255), nullable=False)
    details = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

class Report(db.Model):
    report_id = db.Column(db.Integer, primary_key=True)
    generated_by = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())