import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY    = os.environ.get('SECRET_KEY',    'dev-secret-key-change-in-production')
DATABASE_URI  = os.environ.get('DATABASE_URI',  'sqlite:///tasks.db')
JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', SECRET_KEY)
SMTP_HOST     = os.environ.get('SMTP_HOST',     'smtp.gmail.com')
SMTP_PORT     = int(os.environ.get('SMTP_PORT', 587))
SMTP_USER     = os.environ.get('SMTP_USER',     '')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
PORT          = int(os.environ.get('PORT',       5000))
DEBUG         = os.environ.get('DEBUG',          'false').lower() == 'true'
