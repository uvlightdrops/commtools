"""
WSGI application wrapper for Apache2 + mod_wsgi

Place this in your Apache project root and reference in Apache config:
    WSGIScriptAlias / /var/www/html/shiftplan/wsgi.py
"""

import sys
from pathlib import Path

# Add project to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import Flask app
from shiftplan.api import app as application

# For Apache mod_wsgi
if __name__ == "__main__":
    application.run()
