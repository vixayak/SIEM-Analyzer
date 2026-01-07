from app import app
from models import db, LoginAttempt

with app.app_context():
    deleted = db.session.query(LoginAttempt).delete()
    db.session.commit()
    print(f"Cleared {deleted} SIEM log entries from LoginAttempt table.")
