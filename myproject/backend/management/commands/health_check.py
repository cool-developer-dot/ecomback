"""
Django management command to perform comprehensive health checks.
"""
import os
import psutil
import subprocess
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import connection
from django.core.cache import cache
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = 'Perform comprehensive health checks'

    def add_arguments(self, parser):
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed information'
        )
        parser.add_argument(
            '--critical',
            action='store_true',
            help='Exit with error code if any check fails'
        )

    def handle(self, *args, **options):
        verbose = options['verbose']
        critical = options['critical']
        
        self.stdout.write('🏥 Starting health checks...\n')
        
        checks = [
            self._check_database,
            self._check_cache,
            self._check_static_files,
            self._check_media_files,
            self._check_disk_space,
            self._check_memory_usage,
            self._check_environment,
            self._check_security,
        ]
        
        results = []
        for check in checks:
            try:
                result = check(verbose)
                results.append(result)
            except Exception as e:
                result = {'name': check.__name__, 'status': 'ERROR', 'message': str(e)}
                results.append(result)
        
        # Summary
        self.stdout.write('\n📊 Health Check Summary:')
        self.stdout.write('=' * 50)
        
        passed = 0
        failed = 0
        
        for result in results:
            status_icon = '✅' if result['status'] == 'PASS' else '❌'
            self.stdout.write(f"{status_icon} {result['name']}: {result['status']}")
            
            if result['status'] == 'PASS':
                passed += 1
            else:
                failed += 1
                
            if verbose and result.get('details'):
                for detail in result['details']:
                    self.stdout.write(f"   - {detail}")
        
        self.stdout.write(f'\n📈 Results: {passed} passed, {failed} failed')
        
        if critical and failed > 0:
            self.stdout.write(
                self.style.ERROR('❌ Health checks failed!')
            )
            exit(1)
        elif failed == 0:
            self.stdout.write(
                self.style.SUCCESS('✅ All health checks passed!')
            )

    def _check_database(self, verbose):
        """Check database connectivity and basic operations."""
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            
            # Check if we can query models
            user_count = User.objects.count()
            
            result = {
                'name': 'Database',
                'status': 'PASS',
                'message': 'Database connection successful',
                'details': [f'User count: {user_count}']
            }
            
            if verbose:
                result['details'].extend([
                    f'Engine: {settings.DATABASES["default"]["ENGINE"]}',
                    f'Database: {settings.DATABASES["default"]["NAME"]}'
                ])
            
            return result
            
        except Exception as e:
            return {
                'name': 'Database',
                'status': 'FAIL',
                'message': f'Database connection failed: {str(e)}'
            }

    def _check_cache(self, verbose):
        """Check cache connectivity."""
        try:
            cache.set('health_check', 'ok', 10)
            value = cache.get('health_check')
            
            if value == 'ok':
                return {
                    'name': 'Cache',
                    'status': 'PASS',
                    'message': 'Cache is working',
                    'details': [f'Backend: {settings.CACHES["default"]["BACKEND"]}']
                }
            else:
                return {
                    'name': 'Cache',
                    'status': 'FAIL',
                    'message': 'Cache read/write test failed'
                }
                
        except Exception as e:
            return {
                'name': 'Cache',
                'status': 'FAIL',
                'message': f'Cache connection failed: {str(e)}'
            }

    def _check_static_files(self, verbose):
        """Check static files configuration."""
        static_root = Path(settings.STATIC_ROOT)
        static_url = settings.STATIC_URL
        
        details = [
            f'STATIC_URL: {static_url}',
            f'STATIC_ROOT: {static_root}'
        ]
        
        if static_root.exists():
            return {
                'name': 'Static Files',
                'status': 'PASS',
                'message': 'Static files configured correctly',
                'details': details
            }
        else:
            return {
                'name': 'Static Files',
                'status': 'WARN',
                'message': 'STATIC_ROOT directory does not exist',
                'details': details
            }

    def _check_media_files(self, verbose):
        """Check media files configuration."""
        media_root = Path(settings.MEDIA_ROOT)
        media_url = settings.MEDIA_URL
        
        details = [
            f'MEDIA_URL: {media_url}',
            f'MEDIA_ROOT: {media_root}'
        ]
        
        if media_root.exists():
            return {
                'name': 'Media Files',
                'status': 'PASS',
                'message': 'Media files configured correctly',
                'details': details
            }
        else:
            return {
                'name': 'Media Files',
                'status': 'WARN',
                'message': 'MEDIA_ROOT directory does not exist',
                'details': details
            }

    def _check_disk_space(self, verbose):
        """Check available disk space."""
        try:
            disk_usage = psutil.disk_usage('/')
            free_gb = disk_usage.free / (1024**3)
            total_gb = disk_usage.total / (1024**3)
            usage_percent = (disk_usage.used / disk_usage.total) * 100
            
            details = [
                f'Free space: {free_gb:.1f} GB',
                f'Total space: {total_gb:.1f} GB',
                f'Usage: {usage_percent:.1f}%'
            ]
            
            if usage_percent < 90:
                return {
                    'name': 'Disk Space',
                    'status': 'PASS',
                    'message': 'Sufficient disk space available',
                    'details': details
                }
            else:
                return {
                    'name': 'Disk Space',
                    'status': 'WARN',
                    'message': 'Disk space is running low',
                    'details': details
                }
                
        except Exception as e:
            return {
                'name': 'Disk Space',
                'status': 'ERROR',
                'message': f'Could not check disk space: {str(e)}'
            }

    def _check_memory_usage(self, verbose):
        """Check memory usage."""
        try:
            memory = psutil.virtual_memory()
            available_gb = memory.available / (1024**3)
            total_gb = memory.total / (1024**3)
            usage_percent = memory.percent
            
            details = [
                f'Available: {available_gb:.1f} GB',
                f'Total: {total_gb:.1f} GB',
                f'Usage: {usage_percent:.1f}%'
            ]
            
            if usage_percent < 90:
                return {
                    'name': 'Memory',
                    'status': 'PASS',
                    'message': 'Sufficient memory available',
                    'details': details
                }
            else:
                return {
                    'name': 'Memory',
                    'status': 'WARN',
                    'message': 'Memory usage is high',
                    'details': details
                }
                
        except Exception as e:
            return {
                'name': 'Memory',
                'status': 'ERROR',
                'message': f'Could not check memory: {str(e)}'
            }

    def _check_environment(self, verbose):
        """Check environment variables."""
        required_vars = [
            'DJANGO_SECRET_KEY',
            'DJANGO_ALLOWED_HOSTS',
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.environ.get(var):
                missing_vars.append(var)
        
        if not missing_vars:
            return {
                'name': 'Environment',
                'status': 'PASS',
                'message': 'Required environment variables are set',
                'details': [f'Checked: {", ".join(required_vars)}']
            }
        else:
            return {
                'name': 'Environment',
                'status': 'FAIL',
                'message': f'Missing environment variables: {", ".join(missing_vars)}'
            }

    def _check_security(self, verbose):
        """Check security settings."""
        security_checks = []
        
        # Check DEBUG setting
        if not settings.DEBUG:
            security_checks.append('DEBUG is disabled')
        else:
            security_checks.append('⚠️ DEBUG is enabled (security risk)')
        
        # Check HTTPS settings
        if hasattr(settings, 'SECURE_SSL_REDIRECT') and settings.SECURE_SSL_REDIRECT:
            security_checks.append('HTTPS redirect enabled')
        else:
            security_checks.append('⚠️ HTTPS redirect not enabled')
        
        # Check session security
        if hasattr(settings, 'SESSION_COOKIE_SECURE') and settings.SESSION_COOKIE_SECURE:
            security_checks.append('Secure session cookies enabled')
        else:
            security_checks.append('⚠️ Secure session cookies not enabled')
        
        # Count warnings
        warnings = sum(1 for check in security_checks if '⚠️' in check)
        
        if warnings == 0:
            return {
                'name': 'Security',
                'status': 'PASS',
                'message': 'Security settings are properly configured',
                'details': security_checks
            }
        else:
            return {
                'name': 'Security',
                'status': 'WARN',
                'message': f'{warnings} security warnings found',
                'details': security_checks
            }
