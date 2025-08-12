#!/usr/bin/env python
"""
Production Deployment Script for Django E-commerce Backend
This script validates the production environment and performs necessary setup.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_environment():
    """Check if all required environment variables are set."""
    required_vars = [
        'DJANGO_SECRET_KEY',
        'DJANGO_ALLOWED_HOSTS',
        'DB_NAME',
        'DB_USER', 
        'DB_PASSWORD',
        'DB_HOST',
        'REDIS_URL',
        'EMAIL_HOST',
        'EMAIL_HOST_USER',
        'EMAIL_HOST_PASSWORD',
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        print("Please set these variables in your .env file")
        return False
    
    print("✅ Environment variables check passed")
    return True

def check_secret_key():
    """Validate the secret key meets security requirements."""
    secret_key = os.getenv('DJANGO_SECRET_KEY', '')
    if len(secret_key) < 50:
        print("❌ SECRET_KEY is too short. Must be at least 50 characters.")
        return False
    if secret_key.startswith('django-insecure-'):
        print("❌ SECRET_KEY should not start with 'django-insecure-'")
        return False
    if len(set(secret_key)) < 5:
        print("❌ SECRET_KEY has too few unique characters")
        return False
    
    print("✅ SECRET_KEY validation passed")
    return True

def run_django_checks():
    """Run Django's deployment checks."""
    try:
        result = subprocess.run([
            sys.executable, 'manage.py', 'check', '--deploy'
        ], capture_output=True, text=True, cwd=Path(__file__).parent)
        
        if result.returncode != 0:
            print("❌ Django deployment checks failed:")
            print(result.stdout)
            print(result.stderr)
            return False
        
        print("✅ Django deployment checks passed")
        return True
    except Exception as e:
        print(f"❌ Error running Django checks: {e}")
        return False

def collect_static():
    """Collect static files."""
    try:
        result = subprocess.run([
            sys.executable, 'manage.py', 'collectstatic', '--noinput'
        ], capture_output=True, text=True, cwd=Path(__file__).parent)
        
        if result.returncode != 0:
            print("❌ Static file collection failed:")
            print(result.stderr)
            return False
        
        print("✅ Static files collected successfully")
        return True
    except Exception as e:
        print(f"❌ Error collecting static files: {e}")
        return False

def run_migrations():
    """Run database migrations."""
    try:
        result = subprocess.run([
            sys.executable, 'manage.py', 'migrate'
        ], capture_output=True, text=True, cwd=Path(__file__).parent)
        
        if result.returncode != 0:
            print("❌ Database migrations failed:")
            print(result.stderr)
            return False
        
        print("✅ Database migrations completed")
        return True
    except Exception as e:
        print(f"❌ Error running migrations: {e}")
        return False

def main():
    """Main deployment validation function."""
    print("🚀 Production Deployment Validation")
    print("=" * 50)
    
    # Check environment variables
    if not check_environment():
        sys.exit(1)
    
    # Validate secret key
    if not check_secret_key():
        sys.exit(1)
    
    # Run Django deployment checks
    if not run_django_checks():
        sys.exit(1)
    
    # Collect static files
    if not collect_static():
        sys.exit(1)
    
    # Run migrations
    if not run_migrations():
        sys.exit(1)
    
    print("\n🎉 Production deployment validation completed successfully!")
    print("✅ Your Django application is ready for production deployment")
    print("\n📋 Next steps:")
    print("1. Ensure your web server (nginx) is configured")
    print("2. Set up SSL certificates")
    print("3. Configure your database backups")
    print("4. Set up monitoring and logging")
    print("5. Start your application with: gunicorn --config gunicorn.conf.py myproject.wsgi:application")

if __name__ == "__main__":
    main()
