# Render Deployment Guide

## 🚀 Quick Deployment Steps

### 1. Push to GitHub
```bash
git add .
git commit -m "Prepare for Render deployment"
git push origin main
```

### 2. Create Render Account
- Go to [render.com](https://render.com)
- Sign up with your GitHub account

### 3. Create New Web Service
- Click "New +" → "Web Service"
- Connect your GitHub repository
- Select your Django project repository

### 4. Configure Environment Variables
Add these environment variables in Render dashboard:

#### Required Variables:
```
DJANGO_SECRET_KEY=your-super-secret-key-here-make-it-long-and-random
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your-app-name.onrender.com
CSRF_TRUSTED_ORIGINS=https://your-app-name.onrender.com
```

#### Database Variables (if using Render PostgreSQL):
```
DB_NAME=your_db_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=your_db_host
DB_PORT=5432
```

#### Optional Variables:
```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=your-email@gmail.com
```

### 5. Configure Build Settings
- **Build Command**: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
- **Start Command**: `gunicorn myproject.wsgi`

### 6. Deploy
- Click "Create Web Service"
- Wait for deployment to complete

## 📋 Environment Variables Reference

### Core Django Settings
| Variable | Description | Example |
|----------|-------------|---------|
| `DJANGO_SECRET_KEY` | Secret key for Django | `your-very-long-secret-key` |
| `DJANGO_DEBUG` | Debug mode | `False` |
| `DJANGO_ALLOWED_HOSTS` | Allowed hosts | `your-app.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | CSRF trusted origins | `https://your-app.onrender.com` |

### Database Settings
| Variable | Description | Example |
|----------|-------------|---------|
| `DB_NAME` | Database name | `ecommerce_db` |
| `DB_USER` | Database user | `postgres` |
| `DB_PASSWORD` | Database password | `your_password` |
| `DB_HOST` | Database host | `your-db-host` |
| `DB_PORT` | Database port | `5432` |

### Email Settings
| Variable | Description | Example |
|----------|-------------|---------|
| `EMAIL_BACKEND` | Email backend | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST` | SMTP host | `smtp.gmail.com` |
| `EMAIL_PORT` | SMTP port | `587` |
| `EMAIL_HOST_USER` | Email username | `your-email@gmail.com` |
| `EMAIL_HOST_PASSWORD` | Email password | `your-app-password` |
| `EMAIL_USE_TLS` | Use TLS | `True` |
| `DEFAULT_FROM_EMAIL` | Default from email | `noreply@yourdomain.com` |

## 🔧 Render Configuration

### Build Command
```bash
pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
```

### Start Command
```bash
gunicorn myproject.wsgi
```

### Environment
- **Python**: 3.11
- **Region**: Choose closest to your users

## 🗄️ Database Setup

### Option 1: Render PostgreSQL (Recommended)
1. Create a new PostgreSQL service in Render
2. Copy the connection details
3. Add database environment variables

### Option 2: External Database
- Use any PostgreSQL provider (AWS RDS, DigitalOcean, etc.)
- Add connection details as environment variables

## 📁 Static Files

Static files are automatically collected during build and served by WhiteNoise.

### Static Files Configuration
- **STATIC_URL**: `/static/`
- **STATIC_ROOT**: `staticfiles/`
- **Storage**: WhiteNoise with compression

## 🔒 Security Settings

The following security settings are automatically enabled in production:

- HTTPS redirect
- Secure cookies
- HSTS headers
- XSS protection
- Content type sniffing protection
- CSRF protection

## 🚨 Troubleshooting

### Common Issues

1. **Build Fails**
   - Check requirements.txt syntax
   - Verify all dependencies are listed
   - Check Python version compatibility

2. **Database Connection Error**
   - Verify database environment variables
   - Check database is accessible from Render
   - Ensure database exists

3. **Static Files Not Loading**
   - Check STATIC_ROOT configuration
   - Verify collectstatic runs successfully
   - Check WhiteNoise configuration

4. **500 Server Error**
   - Check application logs in Render dashboard
   - Verify environment variables are set
   - Check database migrations

### Debug Commands
```bash
# Check Django configuration
python manage.py check --deploy

# Test database connection
python manage.py dbshell

# Collect static files
python manage.py collectstatic --noinput

# Run migrations
python manage.py migrate
```

## 📊 Monitoring

### Health Check
Your application includes a health check endpoint:
- **URL**: `/health/`
- **Response**: `OK`

### Logs
- View logs in Render dashboard
- Application logs are automatically captured
- Database logs available if using Render PostgreSQL

## 🔄 Updates

### Deploying Updates
1. Push changes to GitHub
2. Render automatically detects changes
3. Triggers new deployment
4. Zero-downtime deployment

### Rollback
- Previous deployments available in Render dashboard
- One-click rollback to previous version

## 💰 Cost Optimization

### Free Tier
- 750 hours/month
- 512 MB RAM
- Shared CPU
- Perfect for development/testing

### Paid Plans
- $7/month for dedicated resources
- Better performance and reliability
- Custom domains
- SSL certificates included

## 📞 Support

- **Render Documentation**: [docs.render.com](https://docs.render.com)
- **Django Documentation**: [docs.djangoproject.com](https://docs.djangoproject.com)
- **Community Support**: [Render Community](https://community.render.com)
