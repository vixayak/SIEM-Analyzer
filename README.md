# SIEM Dashboard with Kings Store Integration

This project consists of two main components:
1. SIEM Dashboard - A security monitoring system
2. Kings Store - An e-commerce website for t-shirts

## Features

### SIEM Dashboard
- Secure login system with IP-based rate limiting
- Real-time monitoring of Kings Store activities
- User management interface
- Security event logging and analysis

### Kings Store
- E-commerce platform for t-shirts
- User authentication system
- Admin dashboard with user management
- Secure login and signup functionality

## Setup Instructions

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
```bash
cp .env.example .env
```

3. Initialize the database:
```bash
flask db init
flask db migrate
flask db upgrade
```

4. Run the application:
```bash
python app.py
```

## Default Login Credentials

### SIEM Dashboard
- Username: admin
- Password: admin123

### Kings Store Admin
- Username: admin
- Password: admin123

## Security Features
- IP-based rate limiting after 3 failed login attempts
- 5-minute lockout period for failed attempts
- Secure password storage
- Session management
- Activity logging 