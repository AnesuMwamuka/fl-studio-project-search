import os
import logging
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

from app import db
from models import Project, ProjectPlugin, ProjectSample, ScanSession
from flp_parser import parse_flp_file
from audio_fingerprint import fingerprinter

logger = logging.getLogger(__name__)

class ProjectScanner:
    """Scanner for FL Studio project directories"""
    
    def __init__(self):
        self.supported_extensions = {'.flp'}
        self.current_session = None
    
    def scan_directory(self, scan_path: str, recursive: bool = True) -> ScanSession:
        """Scan directory for FL Studio projects"""
        logger.info(f"Starting scan of {scan_path}")
        
        # Create scan session
        self.current_session = ScanSession(
            scan_path=scan_path,
            status='running'
        )
        db.session.add(self.current_session)
        db.session.commit()
        
        try:
            # Find all FLP files
            flp_files = self._find_flp_files(scan_path, recursive)
            self.current_session.projects_found = len(flp_files)
            db.session.commit()
            
            logger.info(f"Found {len(flp_files)} FL Studio project files")
            
            # Process each file
            parsed_count = 0
            error_count = 0
            
            for flp_file in flp_files:
                try:
                    if self._process_project_file(flp_file):
                        parsed_count += 1
                    else:
                        error_count += 1
                except Exception as e:
                    logger.error(f"Error processing {flp_file}: {e}")
                    error_count += 1
                
                # Update progress
                self.current_session.projects_parsed = parsed_count
                self.current_session.errors_count = error_count
                db.session.commit()
            
            # Complete session
            self.current_session.end_time = datetime.utcnow()
            self.current_session.status = 'completed'
            db.session.commit()
            
            logger.info(f"Scan completed: {parsed_count} parsed, {error_count} errors")
            
        except Exception as e:
            logger.error(f"Scan failed: {e}")
            self.current_session.status = 'failed'
            self.current_session.end_time = datetime.utcnow()
            db.session.commit()
            raise
        
        return self.current_session
    
    def _find_flp_files(self, scan_path: str, recursive: bool) -> List[str]:
        """Find all FLP files in directory"""
        flp_files = []
        scan_path = Path(scan_path)
        
        if not scan_path.exists():
            raise ValueError(f"Scan path does not exist: {scan_path}")
        
        if recursive:
            pattern = '**/*.flp'
        else:
            pattern = '*.flp'
        
        for flp_file in scan_path.glob(pattern):
            if flp_file.is_file():
                flp_files.append(str(flp_file))
        
        return flp_files
    
    def _process_project_file(self, filepath: str) -> bool:
        """Process a single FL Studio project file"""
        try:
            # Check if already processed
            existing_project = Project.query.filter_by(filepath=filepath).first()
            if existing_project:
                logger.debug(f"Project already exists: {filepath}")
                return True
            
            # Get file stats
            file_stats = os.stat(filepath)
            
            # Parse FLP file
            try:
                project_data = parse_flp_file(filepath)
                parse_error = None
                is_parsed = True
            except Exception as e:
                logger.warning(f"Failed to parse {filepath}: {e}")
                project_data = {}
                parse_error = str(e)
                is_parsed = False
            
            # Create project record
            project = Project(
                filename=os.path.basename(filepath),
                filepath=filepath,
                title=project_data.get('title', ''),
                artist=project_data.get('artist', ''),
                genre=project_data.get('genre', ''),
                bpm=project_data.get('bpm', 120.0),
                last_modified=datetime.fromtimestamp(file_stats.st_mtime),
                file_size=file_stats.st_size,
                is_parsed=is_parsed,
                parse_error=parse_error
            )
            
            db.session.add(project)
            db.session.flush()  # Get the project ID
            
            if is_parsed:
                # Add plugins
                for plugin_data in project_data.get('plugins', []):
                    plugin = ProjectPlugin(
                        project_id=project.id,
                        plugin_name=plugin_data.get('name', ''),
                        plugin_type=plugin_data.get('type', ''),
                        preset_name=plugin_data.get('preset', ''),
                        channel_number=plugin_data.get('channel', 0)
                    )
                    db.session.add(plugin)
                
                # Add samples
                for sample_data in project_data.get('samples', []):
                    # Generate fingerprint if sample file exists
                    fingerprint_data = None
                    sample_path = sample_data.get('path', '')
                    
                    if sample_path and os.path.exists(sample_path):
                        try:
                            fingerprint_data = fingerprinter.generate_fingerprint(sample_path)
                        except Exception as e:
                            logger.warning(f"Failed to generate fingerprint for {sample_path}: {e}")
                    
                    sample = ProjectSample(
                        project_id=project.id,
                        sample_name=sample_data.get('name', ''),
                        sample_path=sample_path,
                        sample_type=sample_data.get('type', ''),
                        fingerprint_data=fingerprint_data,
                        channel_number=sample_data.get('channel', 0),
                        is_loop=sample_data.get('is_loop', False)
                    )
                    db.session.add(sample)
            
            db.session.commit()
            logger.debug(f"Successfully processed: {filepath}")
            return True
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to process {filepath}: {e}")
            return False
    
    def get_scan_progress(self) -> Optional[Dict]:
        """Get current scan progress"""
        if not self.current_session:
            return None
        
        return {
            'id': self.current_session.id,
            'path': self.current_session.scan_path,
            'status': self.current_session.status,
            'projects_found': self.current_session.projects_found,
            'projects_parsed': self.current_session.projects_parsed,
            'errors_count': self.current_session.errors_count,
            'start_time': self.current_session.start_time.isoformat() if self.current_session.start_time else None
        }

# Global scanner instance
scanner = ProjectScanner()
