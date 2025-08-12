"""
Django management command to backup the database.
"""
import os
import subprocess
from datetime import datetime
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import connection


class Command(BaseCommand):
    help = 'Backup the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            type=str,
            help='Output file path (default: auto-generated)'
        )
        parser.add_argument(
            '--compress',
            action='store_true',
            help='Compress the backup file'
        )

    def handle(self, *args, **options):
        db_settings = settings.DATABASES['default']
        engine = db_settings['ENGINE']
        
        # Create backups directory
        backups_dir = Path('backups')
        backups_dir.mkdir(exist_ok=True)
        
        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        if options['output']:
            output_file = Path(options['output'])
        else:
            output_file = backups_dir / f'backup_{timestamp}.sql'
        
        self.stdout.write(f'🔄 Creating database backup: {output_file}')
        
        try:
            if 'postgresql' in engine:
                self._backup_postgresql(db_settings, output_file)
            elif 'sqlite' in engine:
                self._backup_sqlite(db_settings, output_file)
            else:
                self.stdout.write(
                    self.style.ERROR(f'Unsupported database engine: {engine}')
                )
                return
            
            # Compress if requested
            if options['compress']:
                self._compress_backup(output_file)
            
            self.stdout.write(
                self.style.SUCCESS(f'✅ Backup completed successfully: {output_file}')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Backup failed: {str(e)}')
            )

    def _backup_postgresql(self, db_settings, output_file):
        """Backup PostgreSQL database."""
        cmd = [
            'pg_dump',
            f'--host={db_settings["HOST"]}',
            f'--port={db_settings["PORT"]}',
            f'--username={db_settings["USER"]}',
            f'--dbname={db_settings["NAME"]}',
            '--no-password',
            '--verbose',
            '--clean',
            '--no-owner',
            '--no-privileges',
            f'--file={output_file}'
        ]
        
        env = os.environ.copy()
        if db_settings.get('PASSWORD'):
            env['PGPASSWORD'] = db_settings['PASSWORD']
        
        subprocess.run(cmd, env=env, check=True)

    def _backup_sqlite(self, db_settings, output_file):
        """Backup SQLite database."""
        db_path = db_settings['NAME']
        if not Path(db_path).is_absolute():
            db_path = Path(settings.BASE_DIR) / db_path
        
        subprocess.run(['sqlite3', str(db_path), '.dump'], 
                      stdout=open(output_file, 'w'), check=True)

    def _compress_backup(self, output_file):
        """Compress the backup file."""
        import gzip
        
        compressed_file = output_file.with_suffix('.sql.gz')
        with open(output_file, 'rb') as f_in:
            with gzip.open(compressed_file, 'wb') as f_out:
                f_out.writelines(f_in)
        
        # Remove original file
        output_file.unlink()
        
        self.stdout.write(f'📦 Backup compressed: {compressed_file}')
