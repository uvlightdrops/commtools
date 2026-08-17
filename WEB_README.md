# 🌐 Web Interface

Two versions available:

## 📊 **Development** - Streamlit

**For quick prototyping & testing**

```bash
streamlit run shiftplan/web.py
```

**Access:** `http://localhost:8502`

**Features:**
- ✅ Dashboard (view schedules, assignments)
- ✅ Editor (edit employees, constraints, shifts)
- ✅ Reports (analytics, charts)
- ✅ Config (view configuration)

**No authentication** (development)

---

## 🏭 **Production** - Flask + Apache2

**For deployed systems with HTTP Basic Auth**

### Quick Start

```bash
# 1. Install dependencies
pip install flask werkzeug

# 2. Enable Apache modules
sudo a2enmod wsgi proxy rewrite headers

# 3. Deploy
sudo cp -r . /var/www/html/shiftplan
sudo chown -R www-data:www-data /var/www/html/shiftplan

# 4. Configure Apache
sudo cp apache2-shiftplan.conf /etc/apache2/sites-available/
sudo a2ensite shiftplan
sudo apache2ctl configtest
sudo systemctl reload apache2

# 5. Access
# http://shiftplan.local/
# Login: admin / admin123
```

**Authentication:**
- ✅ HTTP Basic Auth (username/password)
- ✅ Admin-only endpoints
- ✅ Public read-only endpoints

**Endpoints:**
```
Public:
  GET  /                         - Dashboard
  GET  /api/health               - Health check
  GET  /api/configs              - List configurations
  GET  /api/schedule/{config}    - View schedule
  GET  /api/schedule/{config}/download/{format}

Admin (auth required):
  POST /api/admin/solve          - Generate schedule
  GET  /api/admin/employees/{config}
  PUT  /api/admin/employees/{config}
  GET  /api/admin/constraints/{config}
  PUT  /api/admin/constraints/{config}
  GET  /api/admin/stats
```

---

## 📖 Documentation

See **[doc/web-deployment.md](./doc/web-deployment.md)** for:
- Installation & Setup
- Security Configuration
- API Reference
- Troubleshooting
- Maintenance

---

## 🔄 Comparison

| Feature | Streamlit | Flask+Apache2 |
|---------|-----------|---------------|
| **Type** | Development | Production |
| **Auth** | None | HTTP Basic |
| **Performance** | Good | Excellent |
| **Scalability** | Single-threaded | Multi-process |
| **Setup** | Simple | Moderate |
| **Security** | Basic | Enterprise |

---

## 🚀 Recommended Workflow

1. **Develop locally** with Streamlit
2. **Test API** with curl/postman
3. **Deploy to staging** with Flask
4. **Production** with Apache2 + HTTPS

---

**Version:** 0.1.0
