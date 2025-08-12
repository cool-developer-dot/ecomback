#!/usr/bin/env python
"""
Production management script for myproject.
"""
import os
import sys
from pathlib import Path

# Add the project directory to the Python path
project_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(project_dir))

# Set the Django settings module for production
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings_production')

def main():
    """Run production management commands."""
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    
    # Add production-specific commands
    if len(sys.argv) > 1 and sys.argv[1] == 'deploy':
        deploy()
    else:
        execute_from_command_line(sys.argv)

def deploy():
    """Production deployment checklist."""
    print("🚀 Starting production deployment...")
    
    # Check environment variables
    required_env_vars = [
        'DJANGO_SECRET_KEY',
        'DJANGO_ALLOWED_HOSTS',
        'DB_NAME',
        'DB_USER',
        'DB_PASSWORD',
        'DB_HOST',
        'REDIS_URL',
    ]
    
    missing_vars = []
    for var in required_env_vars:
        if not os.environ.get(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        print("Please set these variables in your .env file")
        sys.exit(1)
    
    print("✅ Environment variables check passed")
    
    # Run Django checks
    os.system("python manage.py check --deploy")
    
    # Collect static files
    print("📦 Collecting static files...")
    os.system("python manage.py collectstatic --noinput")
    
    # Run migrations
    print("🗄️ Running database migrations...")
    os.system("python manage.py migrate")
    
    # Create logs directory
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    print("✅ Production deployment ready!")
    print("🎯 Start the server with: gunicorn --config gunicorn.conf.py myproject.wsgi:application")

if __name__ == '__main__':
    main()
