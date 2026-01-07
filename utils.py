# import redis

import smtplib
from datetime import datetime
import os
from dotenv import load_dotenv
import pytz

# Load environment variables
load_dotenv()

# Mock Redis client for development (in-memory only)
import time
class MockRedisClient:
    def __init__(self):
        self._store = {}
        self._expiries = {}
    def get(self, key):
        if key in self._expiries and time.time() > self._expiries[key]:
            self.delete(key)
            return None
        return self._store.get(key)
    def setex(self, key, seconds, value):
        self._store[key] = value
        self._expiries[key] = time.time() + seconds
    def delete(self, key):
        self._store.pop(key, None)
        self._expiries.pop(key, None)
    def scan_iter(self, pattern):
        import fnmatch
        now = time.time()
        for key in list(self._store):
            if key in self._expiries and now > self._expiries[key]:
                self.delete(key)
                continue
            if fnmatch.fnmatch(key, pattern):
                yield key
    def ttl(self, key):
        if key not in self._expiries:
            return -2
        ttl = int(self._expiries[key] - time.time())
        return ttl if ttl > 0 else -2
redis_client = MockRedisClient()

def get_ist_time():
    """Convert current UTC time to IST"""
    utc_time = datetime.utcnow()
    ist_tz = pytz.timezone('Asia/Kolkata')
    return pytz.utc.localize(utc_time).astimezone(ist_tz)

def send_security_alert_email(ip_address, username, failed_attempts):
    try:
        print("\n=== Starting Email Send Process ===")
        gmail_user = "hekkertesting@gmail.com"
        gmail_password = "ebzb hcfo uzpb fdrg"
        recipient = "vkmenonn@gmail.com"

        # Get current time in IST
        ist_time = get_ist_time()

        message = f"""
        Security Alert!
        
        Multiple failed login attempts detected:
        - IP Address: {ip_address}
        - Username Attempted: {username}
        - Number of Failed Attempts: {failed_attempts}
        - Time (IST): {ist_time.strftime('%Y-%m-%d %H:%M:%S %Z')}
        
        This could be a potential security breach attempt.
        """

        print("1. Preparing email...")
        email_text = f"Subject: Security Alert: Multiple Failed Login Attempts\n\n{message}".encode('utf-8')
        
        print("2. Connecting to SMTP server...")
        server = smtplib.SMTP('smtp.gmail.com', 587)
        
        print("3. Starting TLS...")
        server.starttls()
        
        print("4. Logging in...")
        server.login(gmail_user, gmail_password)
        
        print("5. Sending email...")
        server.sendmail(gmail_user, recipient, email_text)
        
        print("6. Closing connection...")
        server.quit()
        
        print("📧 Email alert sent successfully!")
        return True
    except Exception as e:
        print(f"❌ Error sending email: {str(e)}")
        print(f"Error type: {type(e)}")
        return False 