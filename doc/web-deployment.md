# Web Interface - Deployment Guide

## 🚀 Quick Start

### **Development (Streamlit)**

```bash
cd /home/flow/dev_flow/commtools

# Run Streamlit UI
streamlit run shiftplan/web.py

# Access at: http://localhost:8502
```

**Features:**
- 📊 Dashboard (read-only schedule view)
- ✏️ Editor (edit employees, constraints, shifts)
- 📈 Reports (analytics & charts)
- ⚙️ Config (view configuration)

---

## 🏭 Production (Flask + Apache2)

### 1. **Installation**

```bash
# Install dependencies
pip install flask werkzeug

# Enable Apache modules
sudo a2enmod wsgi
sudo a2enmod proxy
sudo a2enmod rewrite
sudo a2enmod headers
```

### 2. **Deploy Files**

```bash
# Copy to Apache root
sudo cp -r /home/flow/dev_flow/commtools /var/www/html/shiftplan
sudo chown -R www-data:www-data /var/www/html/shiftplan
sudo chmod -R 755 /var/www/html/shiftplan
```

### 3. **Configure Apache**

```bash
# Copy config
sudo cp apache2-shiftplan.conf /etc/apache2/sites-available/

# Enable site
sudo a2ensite shiftplan

# Test config
sudo apache2ctl configtest
# Output: Syntax OK

# Reload Apache
sudo systemctl reload apache2
```

### 4. **Access Application**

```
http://shiftplan.local/
```

**With Authentication:**
```bash
# Admin credentials (change these!)
Username: admin
Password: admin123

# In browser, you'll be prompted for HTTP Basic Auth
```

---

## 🔐 Security Setup

### 1. **Change Default Credentials**

Edit `shiftplan/api.py`:

```python
ADMIN_USERNAME = "your_username"
ADMIN_PASSWORD_HASH = generate_password_hash("your_secure_password")
```

**Generate hash:**
```python
from werkzeug.security import generate_password_hash
print(generate_password_hash("your_password"))
```

### 2. **HTTPS Setup (Recommended)**

```bash
# Install Certbot
sudo apt install certbot python3-certbot-apache

# Generate certificate
sudo certbot certonly --apache -d shiftplan.local

# Update Apache config with SSL paths (see apache2-shiftplan.conf commented section)

# Auto-renewal
sudo systemctl enable certbot.timer
```

### 3. **Firewall**

```bash
# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

---

## 📡 API Endpoints

### **Public Endpoints** (No Auth)

```
GET  /                          # Dashboard
GET  /api/health                # Health check
GET  /api/configs               # List configs
GET  /api/config/{name}         # Get config details
GET  /api/schedule/{config}     # Get schedule data
GET  /api/schedule/{config}/download/{format}
     # Formats: csv, xlsx, schedule_xlsx, rosters_xlsx, roster_csv, roster_xlsx
```

### **Admin Endpoints** (HTTP Basic Auth Required)

```
POST /api/admin/solve                    # Generate new schedule
GET  /api/admin/employees/{config}       # List employees
PUT  /api/admin/employees/{config}       # Update employees
GET  /api/admin/constraints/{config}     # Get constraints
PUT  /api/admin/constraints/{config}     # Update constraints
GET  /api/admin/stats                    # Schedule statistics
```

---

## 📊 Example API Calls

### **Get Configurations**
```bash
curl http://shiftplan.local/api/configs
```

### **Get Schedule**
```bash
curl http://shiftplan.local/api/schedule/t.yaml
```

### **Download Excel Schedule** (Public)
```bash
curl -O http://shiftplan.local/api/schedule/t.yaml/download/xlsx
```

### **Generate New Schedule** (Admin, with auth)
```bash
curl -u admin:admin123 \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"config": "t.yaml"}' \
  http://shiftplan.local/api/admin/solve
```

### **Update Constraints** (Admin)
```bash
curl -u admin:admin123 \
  -X PUT \
  -H "Content-Type: application/json" \
  -d '{
    "min_shifts": 2,
    "max_shifts": 3,
    "min_rest_hours": 6
  }' \
  http://shiftplan.local/api/admin/constraints/t.yaml
```

### **Get Statistics** (Admin)
```bash
curl -u admin:admin123 \
  http://shiftplan.local/api/admin/stats
```

---

## 🐛 Troubleshooting

### **403 Forbidden**

**Cause:** File permissions  
**Fix:**
```bash
sudo chown -R www-data:www-data /var/www/html/shiftplan
sudo chmod -R 755 /var/www/html/shiftplan
sudo chmod -R 755 /home/flow/dev_data/commtools  # Output dir
```

### **500 Internal Server Error**

**Check logs:**
```bash
sudo tail -100 /var/log/apache2/shiftplan_error.log
```

**Common issues:**
- Missing dependencies: `pip install flask werkzeug`
- Python path issues: Check `WSGIDaemonProcess`
- File permissions: See 403 fix above

### **Auth Not Working**

**Fix:**
```bash
# Add WSGIPassAuthorization
# Already in apache2-shiftplan.conf
```

### **Slow Performance**

**Optimize:**
```bash
# Increase worker processes in Apache config
WSGIDaemonProcess shiftplan ... processes=4 threads=20
```

---

## 🔄 Updates & Maintenance

### **Update Application Code**

```bash
cd /var/www/html/shiftplan
git pull origin main
sudo systemctl reload apache2
```

### **Backup Configuration**

```bash
# Backup employee/shift configs
tar -czf backup_$(date +%Y%m%d).tar.gz events/

# Backup generated schedules
tar -czf schedules_$(date +%Y%m%d).tar.gz ~/dev_data/commtools/
```

### **Monitor Apache**

```bash
# View live logs
sudo tail -f /var/log/apache2/shiftplan_access.log

# Count requests
sudo tail -100 /var/log/apache2/shiftplan_access.log | wc -l

# Check server status
sudo systemctl status apache2
```

---

## 📝 Configuration Files

| File | Purpose |
|------|---------|
| `shiftplan/web.py` | Streamlit dev interface |
| `shiftplan/api.py` | Flask production API |
| `shiftplan/wsgi.py` | WSGI wrapper for Apache |
| `apache2-shiftplan.conf` | Apache Virtual Host config |

---

## 🚀 Next Steps

1. **Development:** Run `streamlit run shiftplan/web.py`
2. **Testing:** Deploy to staging with `python -m flask --app shiftplan.api run`
3. **Production:** Use Apache + mod_wsgi as described
4. **Monitoring:** Set up log rotation and alerts

---

**Version:** 0.1.0 | **Updated:** 2026-08-17
