from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from models import db, StoreUser, LoginAttempt
from kings_store import kings_store
from utils import redis_client, send_security_alert_email

# Load environment variables
load_dotenv()

# Disable deprecated environment variables
os.environ.pop('FLASK_ENV', None)

app = Flask(__name__)

# Core configuration
app.config.update(
    SECRET_KEY=os.getenv('SECRET_KEY', 'your-secret-key'),
    SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'sqlite:///siem.db'),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    DEBUG=True,
    SESSION_COOKIE_PATH='/'
)

# Email configuration
app.config.update(
    MAIL_SERVER='smtp.gmail.com',
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USERNAME='hekkertesting@gmail.com',
    MAIL_PASSWORD='ebzb hcfo uzpb fdrg',
    MAIL_DEFAULT_SENDER='hekkertesting@gmail.com',
    MAIL_DEBUG=True
)

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'kings_store.login'

# Register blueprints
app.register_blueprint(kings_store)

# Login manager
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(StoreUser, int(user_id))

# Routes
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        ip_address = request.remote_addr
        
        # Check if IP is blocked for SIEM specifically
        if redis_client.get(f'blocked:siem:{ip_address}'):
            flash('Too many failed attempts from this IP. Please try again in 5 minutes.', 'error')
            return render_template('login.html')

        # Check if username is blocked for SIEM
        if redis_client.get(f'blocked:siem:user:{username}'):
            flash('Too many failed attempts for this username. Please try again in 5 minutes.', 'error')
            return render_template('login.html')
        
        user = StoreUser.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            attempt = LoginAttempt(ip_address=ip_address, username=username, success=True, source='siem')
            attempt.save()
            # Clear any existing failed attempt counters for this username
            redis_client.delete(f'failed:siem:user:{username}')
            return redirect(url_for('dashboard'))
        else:
            # Record failed attempt
            attempt = LoginAttempt(ip_address=ip_address, username=username, success=False, source='siem')
            attempt.save()
            
            # Check failed attempts for this username in the last 5 minutes
            five_minutes_ago = datetime.utcnow() - timedelta(minutes=5)
            failed_username_attempts = LoginAttempt.query.filter(
                LoginAttempt.username == username,
                LoginAttempt.success == False,
                LoginAttempt.source == 'siem',
                LoginAttempt.timestamp >= five_minutes_ago
            ).count()

            # Check failed attempts from this IP in the last 5 minutes
            failed_ip_attempts = LoginAttempt.query.filter(
                LoginAttempt.ip_address == ip_address,
                LoginAttempt.success == False,
                LoginAttempt.source == 'siem',
                LoginAttempt.timestamp >= five_minutes_ago
            ).count()
            
            print(f"Failed attempts for username {username} in SIEM: {failed_username_attempts}")
            print(f"Failed attempts for IP {ip_address} in SIEM: {failed_ip_attempts}")
            
            # Block if either username or IP exceeds limit
            if failed_username_attempts >= 3:
                # Block username for 5 minutes
                redis_client.setex(f'blocked:siem:user:{username}', 300, '1')
                flash('Too many failed attempts for this username. Please try again in 5 minutes.', 'error')
                # Send security alert email
                print("Attempting to send security alert email for username...")
                send_security_alert_email(ip_address, username, failed_username_attempts)
            elif failed_ip_attempts >= 5:  # Higher threshold for IP-based blocking
                # Block IP for 5 minutes
                redis_client.setex(f'blocked:siem:{ip_address}', 300, '1')
                flash('Too many failed attempts from this IP. Please try again in 5 minutes.', 'error')
                # Send security alert email
                print("Attempting to send security alert email for IP...")
                send_security_alert_email(ip_address, username, failed_ip_attempts)
            else:
                flash('Invalid credentials. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if not current_user.is_authenticated:
        return redirect(url_for('login'))  # SIEM login only

    # Get recent login attempts from Kings Store only
    recent_attempts = LoginAttempt.query.filter_by(source='kings_store').order_by(LoginAttempt.timestamp.desc()).limit(10).all()

    # Fetch currently blocked IPs from Redis
    blocked_ips = []
    for key in redis_client.scan_iter('blocked:siem:*'):
        ip = key.decode().split(':')[-1]
        ttl = redis_client.ttl(key)
        if ttl > 0:
            from datetime import datetime, timedelta
            expiry = datetime.utcnow() + timedelta(seconds=ttl)
            blocked_ips.append({'ip': ip, 'expires_at': expiry.strftime('%Y-%m-%d %H:%M:%S UTC')})
    blocked_ips = sorted(blocked_ips, key=lambda x: x['expires_at'])

    return render_template('dashboard.html', recent_attempts=recent_attempts, blocked_ips=blocked_ips)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create default admin user if not exists
        if not StoreUser.query.filter_by(username='admin').first():
            admin = StoreUser(username='admin', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    app.run(host='127.0.0.1', port=5003) 