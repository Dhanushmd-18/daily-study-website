# Deployment Guide - Study Tracker

## 🚀 Production Deployment

This guide helps you deploy the Study Tracker application to a production environment.

---

## 📋 Prerequisites

- Python 3.8 or higher
- pip or conda
- A domain name (optional, but recommended)
- SSL/TLS certificate (for HTTPS)
- A server (local machine, VPS, cloud provider)

---

## 🔧 Production Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
pip install gunicorn  # Production WSGI server
```

### 2. Create .env File
```bash
# Create .env file for environment variables
cat > .env << EOF
FLASK_ENV=production
FLASK_DEBUG=0
SECRET_KEY=your-secure-random-key-here
DATABASE_PATH=/var/data/study.db
EOF
```

Generate a secure secret key:
```python
import secrets
print(secrets.token_hex(32))
```

### 3. Update Configuration
```python
# In app.py, add:
import os
from dotenv import load_dotenv

load_dotenv()

app.secret_key = os.environ.get('SECRET_KEY')
app.debug = os.environ.get('FLASK_DEBUG', False)
```

### 4. Database Setup
```bash
# Create data directory (if using external DB path)
mkdir -p /var/data
python app.py  # Initialize database
```

### 5. Start with Gunicorn
```bash
# Single worker (for testing)
gunicorn --bind 0.0.0.0:5000 app:app

# Multiple workers (production)
gunicorn --workers 4 --bind 0.0.0.0:5000 app:app

# With auto-reload on file changes
gunicorn --workers 4 --reload --bind 0.0.0.0:5000 app:app
```

---

## 🔒 Security Hardening

### 1. Update Flask Configuration
```python
# In app.py
app.config['SESSION_COOKIE_SECURE'] = True  # HTTPS only
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'
```

### 2. Set Up HTTPS
```bash
# Using Let's Encrypt with certbot
sudo certbot certonly --standalone -d yourdomain.com
```

### 3. Configure Nginx Reverse Proxy
```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}
```

### 4. Enable Security Headers
```python
@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    return response
```

---

## 📦 Database Backup

### Automated Daily Backup
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backups/study-tracker"
DB_FILE="/var/data/study.db"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR
cp $DB_FILE $BACKUP_DIR/study_$DATE.db

# Keep only last 30 days of backups
find $BACKUP_DIR -name "study_*.db" -mtime +30 -delete
```

Add to crontab:
```bash
crontab -e
# Add: 0 2 * * * /path/to/backup.sh
```

### Restore from Backup
```bash
cp /backups/study-tracker/study_[DATE].db /var/data/study.db
```

---

## 📊 Monitoring & Logging

### Application Logs
```bash
# View logs
tail -f app.log

# Rotate logs with logrotate
cat > /etc/logrotate.d/study-tracker << EOF
/path/to/app.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0640 www-data www-data
}
EOF
```

### Monitor with Systemd
```bash
# Create service file
cat > /etc/systemd/system/study-tracker.service << EOF
[Unit]
Description=Study Tracker Flask App
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/study-tracker
ExecStart=/usr/bin/gunicorn --workers 4 --bind 127.0.0.1:5000 app:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start
sudo systemctl enable study-tracker
sudo systemctl start study-tracker
sudo systemctl status study-tracker
```

---

## 🔄 Updates & Maintenance

### Update Dependencies
```bash
pip list --outdated
pip install --upgrade -r requirements.txt
```

### Database Maintenance
```bash
# Vacuum (optimize) database
python -c "import sqlite3; conn = sqlite3.connect('study.db'); conn.execute('VACUUM'); conn.close()"
```

### Cache Clearing
```bash
rm -f static/chart.png
```

---

## 📈 Performance Optimization

### 1. Enable Gzip Compression
```nginx
gzip on;
gzip_types text/html text/css text/javascript application/json;
gzip_min_length 1000;
```

### 2. Static File Caching
```nginx
location /static/ {
    expires 7d;
    add_header Cache-Control "public, immutable";
}
```

### 3. Database Indexing
```sql
CREATE INDEX IF NOT EXISTS idx_study_username ON study(username);
CREATE INDEX IF NOT EXISTS idx_study_date ON study(date);
CREATE INDEX IF NOT EXISTS idx_goals_username ON goals(username);
```

---

## 📞 Troubleshooting

### Port Already in Use
```bash
lsof -i :5000
kill -9 [PID]
```

### Permission Denied (Database)
```bash
chmod 666 study.db
chown www-data:www-data study.db
```

### Module Not Found
```bash
# Check Python executable
which python3
python3 -m pip install -r requirements.txt
```

### HTTPS Certificate Issues
```bash
# Check certificate expiration
openssl x509 -in /etc/letsencrypt/live/yourdomain.com/fullchain.pem -noout -dates

# Auto-renew with certbot
certbot renew --dry-run
```

---

## 🆘 Recovery Procedures

### Emergency Backup
```bash
cp -r /var/data/study.db /root/emergency_backup.db
```

### Reset Application
```bash
# Backup current database
cp study.db study.db.bak

# Reinitialize
rm study.db
python app.py
```

---

## 📝 Checklist Before Going Live

- [ ] Change `SECRET_KEY` to a secure random value
- [ ] Set `DEBUG = False` in production
- [ ] Enable HTTPS with valid certificate
- [ ] Configure database backups
- [ ] Set up logging and monitoring
- [ ] Configure error notifications
- [ ] Test all features in production environment
- [ ] Set up SSL/TLS headers
- [ ] Create admin backup account
- [ ] Document deployment process
- [ ] Set up monitoring alerts

---

**Your Study Tracker is now production-ready! 🚀**
