from flask import Flask, request, jsonify, session, render_template, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_cors import CORS
import bcrypt
import hashlib
from web3 import Web3  # For blockchain (optional)
from models import db, User, Internship, Application, Certificate, LogbookEntry, SkillModule, UserProgress, SystemLog, Report
from functools import wraps  # For role decorator

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object('config.Config')
db.init_app(app)
login_manager = LoginManager(app)
CORS(app)

# Blockchain setup (optional)
w3 = Web3(Web3.HTTPProvider('https://mainnet.infura.io/v3/YOUR_INFURA_PROJECT_ID'))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Helper: Hash password
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

# Helper: Check password
def check_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# Helper: Generate verification code
def generate_verification_code(cert_id, salt='salt123'):
    return hashlib.sha256(f'cert_{cert_id}_{salt}'.encode()).hexdigest()

# Role-based access decorator
def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if current_user.role not in roles:
                return jsonify({'error': 'Access denied'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Root route
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

# Static files
@app.route('/<path:path>')
def static_files(path):
    return send_from_directory(app.static_folder, path)

# Registration with error handling
@app.route('/register', methods=['POST'])
def register():
    try:
        data = request.json
        if not all(key in data for key in ['full_name', 'username', 'email', 'password', 'role']):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Check for duplicates
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already exists'}), 409
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username already exists'}), 409
        
        hashed_pw = hash_password(data['password'])
        user = User(full_name=data['full_name'], username=data['username'], email=data['email'], password_hash=hashed_pw, role=data['role'])
        db.session.add(user)
        db.session.commit()
        return jsonify({'message': 'User registered successfully'}), 201
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Registration error: {str(e)}')
        return jsonify({'error': 'Registration failed'}), 500

# Login with improved checks
@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.json
        user = User.query.filter_by(email=data['email']).first()
        if user and check_password(data['password'], user.password_hash):
            login_user(user)
            log = SystemLog(user_id=user.user_id, action='login', details='User logged in')
            db.session.add(log)
            db.session.commit()
            return jsonify({'message': 'Logged in', 'role': user.role}), 200
        return jsonify({'error': 'Invalid credentials'}), 401
    except Exception as e:
        app.logger.error(f'Login error: {str(e)}')
        return jsonify({'error': 'Login failed'}), 500

@app.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({'message': 'Logged out'}), 200

# Internships (now role-restricted: only industry or admin can post)
@app.route('/internships', methods=['GET', 'POST'])
@login_required
def internships():
    if request.method == 'POST':
        if current_user.role not in ['industry', 'admin']:
            return jsonify({'error': 'Only industry or admin can post internships'}), 403
        data = request.json
        internship = Internship(title=data['title'], company=data['company'], description=data.get('description'),
                                location=data.get('location'), duration=data.get('duration'), posted_by=current_user.user_id)
        db.session.add(internship)
        db.session.commit()
        return jsonify({'message': 'Internship posted'}), 201
    internships = Internship.query.all()
    return jsonify([{'id': i.internship_id, 'title': i.title, 'company': i.company} for i in internships])

# Applications (students only)
@app.route('/applications', methods=['GET', 'POST'])
@login_required
@role_required('student')
def applications():
    if request.method == 'POST':
        data = request.json
        app = Application(student_id=current_user.user_id, internship_id=data['internship_id'])
        db.session.add(app)
        db.session.commit()
        return jsonify({'message': 'Application submitted'}), 201
    apps = Application.query.filter_by(student_id=current_user.user_id).all()
    return jsonify([{'id': a.application_id, 'internship': a.internship.title, 'status': a.status} for a in apps])

# Certificates (faculty/admin only)
@app.route('/certificates', methods=['GET', 'POST'])
@login_required
@role_required('faculty', 'admin')
def certificates():
    if request.method == 'POST':
        data = request.json
        cert = Certificate(application_id=data['application_id'], issued_by=current_user.user_id,
                           verification_code=generate_verification_code(data['application_id']),
                           blockchain_hash=data.get('blockchain_hash'), details=data.get('details'))
        db.session.add(cert)
        db.session.commit()
        return jsonify({'message': 'Certificate issued'}), 201
    certs = Certificate.query.all()
    return jsonify([{'id': c.certificate_id, 'verification_code': c.verification_code, 'blockchain_hash': c.blockchain_hash} for c in certs])

@app.route('/verify-certificate/<code>', methods=['GET'])
def verify_certificate(code):
    cert = Certificate.query.filter_by(verification_code=code).first()
    if cert:
        if cert.blockchain_hash:
            if not w3.is_connected():
                return jsonify({'valid': False, 'message': 'Blockchain connection failed'}), 500
            # Add blockchain verification logic here if needed
            return jsonify({'valid': True, 'details': cert.details}), 200
        return jsonify({'valid': True, 'details': cert.details}), 200
    return jsonify({'valid': False}), 404

# Logbook (students only)
@app.route('/logbook', methods=['GET', 'POST'])
@login_required
@role_required('student')
def logbook():
    if request.method == 'POST':
        data = request.json
        entry = LogbookEntry(student_id=current_user.user_id, internship_id=data['internship_id'],
                             entry_date=data['entry_date'], description=data['description'])
        db.session.add(entry)
        db.session.commit()
        return jsonify({'message': 'Entry added'}), 201
    entries = LogbookEntry.query.filter_by(student_id=current_user.user_id).all()
    return jsonify([{'date': e.entry_date, 'description': e.description} for e in entries])

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)