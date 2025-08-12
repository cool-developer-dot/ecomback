# Production Deployment Guide

## 🚀 Quick Start

1. **Set up environment variables** (copy from `env.example`)
2. **Run deployment validation**: `python deploy_production.py`
3. **Deploy with Docker**: `docker-compose up -d`

## 📋 Pre-Deployment Checklist

### ✅ Environment Setup
- [ ] Copy `env.example` to `.env` and configure all variables
- [ ] Generate a secure SECRET_KEY (at least 50 characters)
- [ ] Set DEBUG=False
- [ ] Configure ALLOWED_HOSTS with your domain
- [ ] Set up CSRF_TRUSTED_ORIGINS for HTTPS

### ✅ Database Setup
- [ ] PostgreSQL server running
- [ ] Database created and accessible
- [ ] Database user with proper permissions
- [ ] Connection tested

### ✅ Email Configuration
- [ ] SMTP server configured
- [ ] Email credentials set
- [ ] Test email sending

### ✅ Security Configuration
- [ ] SSL certificates ready
- [ ] Firewall rules configured
- [ ] Rate limiting enabled
- [ ] CORS settings configured

## 🔧 Environment Variables

### Required Variables
```bash
# Django Core
DJANGO_SECRET_KEY=your-very-long-and-secure-secret-key-here
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Database
DB_NAME=ecommerce_db
DB_USER=postgres
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/1

# Email
EMAIL_HOST=smtp.yourdomain.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@yourdomain.com
EMAIL_HOST_PASSWORD=your-email-password
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# Security
DJANGO_SECURE=True
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000

# CORS
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

## 🐳 Docker Deployment

### 1. Build and Deploy
```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f web
```

### 2. Database Migration
```bash
# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser
```

### 3. Static Files
```bash
# Collect static files
docker-compose exec web python manage.py collectstatic --noinput
```

## 🔒 Security Hardening

### 1. SSL/TLS Configuration
- Use Let's Encrypt for free SSL certificates
- Configure automatic renewal
- Enable HSTS headers

### 2. Firewall Rules
```bash
# Allow only necessary ports
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw enable
```

### 3. Database Security
- Use strong passwords
- Limit database access to application server
- Enable SSL connections
- Regular backups

### 4. Application Security
- Rate limiting enabled
- CORS properly configured
- CSRF protection active
- XSS protection headers

## 📊 Monitoring & Logging

### 1. Application Logs
```bash
# View application logs
docker-compose logs -f web

# View nginx logs
docker-compose logs -f nginx
```

### 2. Health Checks
- Application health: `https://yourdomain.com/health/`
- Database connectivity
- Redis connectivity
- Static file serving

### 3. Performance Monitoring
- Set up Sentry for error tracking
- Monitor database performance
- Track response times
- Monitor resource usage

## 🔄 Backup Strategy

### 1. Database Backups
```bash
# Automated backup script
docker-compose exec web python manage.py backup_database --compress

# Manual backup
pg_dump -h localhost -U postgres ecommerce_db > backup.sql
```

### 2. File Backups
- Static files backup
- Media files backup
- Configuration files backup

### 3. Backup Schedule
- Daily database backups
- Weekly full backups
- Monthly archive backups

## 🚨 Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Check database credentials
   - Verify database server is running
   - Test connection manually

2. **Static Files Not Loading**
   - Run `collectstatic`
   - Check nginx configuration
   - Verify file permissions

3. **SSL Certificate Issues**
   - Check certificate validity
   - Verify nginx SSL configuration
   - Test with SSL checker

4. **Performance Issues**
   - Monitor database queries
   - Check Redis connectivity
   - Review nginx logs

### Emergency Procedures

1. **Application Down**
   ```bash
   # Restart services
   docker-compose restart
   
   # Check logs
   docker-compose logs web
   ```

2. **Database Issues**
   ```bash
   # Check database status
   docker-compose exec db pg_isready
   
   # Restore from backup if needed
   psql -h localhost -U postgres ecommerce_db < backup.sql
   ```

## 📈 Performance Optimization

### 1. Database Optimization
- Add database indexes
- Optimize queries
- Use connection pooling
- Regular VACUUM and ANALYZE

### 2. Caching Strategy
- Redis for session storage
- Database query caching
- Static file caching
- CDN for media files

### 3. Application Optimization
- Enable gzip compression
- Optimize static files
- Use CDN for assets
- Monitor memory usage

## 🔄 Updates & Maintenance

### 1. Application Updates
```bash
# Pull latest code
git pull origin main

# Update dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Restart services
docker-compose restart
```

### 2. Security Updates
- Regular dependency updates
- Security patch monitoring
- SSL certificate renewal
- Firewall rule updates

### 3. Performance Monitoring
- Regular performance audits
- Database optimization
- Cache hit rate monitoring
- Response time tracking

## 📞 Support

For deployment issues:
1. Check logs: `docker-compose logs`
2. Run validation: `python deploy_production.py`
3. Test health endpoint: `/health/`
4. Review this documentation

## 🔗 Useful Commands

```bash
# Check deployment status
python deploy_production.py

# View all logs
docker-compose logs

# Restart specific service
docker-compose restart web

# Access database
docker-compose exec db psql -U postgres ecommerce_db

# Run Django shell
docker-compose exec web python manage.py shell

# Create backup
docker-compose exec web python manage.py backup_database

# Check health
curl https://yourdomain.com/health/
```
