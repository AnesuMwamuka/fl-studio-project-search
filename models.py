from app import db
from datetime import datetime
from sqlalchemy import Text, Integer, String, DateTime, Float, Boolean

class Project(db.Model):
    """FL Studio project metadata"""
    id = db.Column(Integer, primary_key=True)
    filename = db.Column(String(255), nullable=False)
    filepath = db.Column(String(500), nullable=False, unique=True)
    title = db.Column(String(255))
    artist = db.Column(String(255))
    genre = db.Column(String(100))
    bpm = db.Column(Float)
    created_date = db.Column(DateTime, default=datetime.utcnow)
    last_modified = db.Column(DateTime)
    file_size = db.Column(Integer)
    is_parsed = db.Column(Boolean, default=False)
    parse_error = db.Column(Text)
    
    # Relationships
    plugins = db.relationship('ProjectPlugin', backref='project', lazy=True, cascade='all, delete-orphan')
    samples = db.relationship('ProjectSample', backref='project', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Project {self.filename}>'

class ProjectPlugin(db.Model):
    """Plugins used in FL Studio projects"""
    id = db.Column(Integer, primary_key=True)
    project_id = db.Column(Integer, db.ForeignKey('project.id'), nullable=False)
    plugin_name = db.Column(String(255), nullable=False)
    plugin_type = db.Column(String(100))  # VST, VST3, Built-in, etc.
    preset_name = db.Column(String(255))
    channel_number = db.Column(Integer)
    
    def __repr__(self):
        return f'<ProjectPlugin {self.plugin_name}>'

class ProjectSample(db.Model):
    """Audio samples and loops used in projects"""
    id = db.Column(Integer, primary_key=True)
    project_id = db.Column(Integer, db.ForeignKey('project.id'), nullable=False)
    sample_name = db.Column(String(255), nullable=False)
    sample_path = db.Column(String(500))
    sample_type = db.Column(String(50))  # wav, mp3, etc.
    duration = db.Column(Float)
    fingerprint_data = db.Column(Text)  # JSON string of audio fingerprint
    channel_number = db.Column(Integer)
    is_loop = db.Column(Boolean, default=False)
    
    def __repr__(self):
        return f'<ProjectSample {self.sample_name}>'

class ScanSession(db.Model):
    """Track scanning sessions"""
    id = db.Column(Integer, primary_key=True)
    scan_path = db.Column(String(500), nullable=False)
    start_time = db.Column(DateTime, default=datetime.utcnow)
    end_time = db.Column(DateTime)
    projects_found = db.Column(Integer, default=0)
    projects_parsed = db.Column(Integer, default=0)
    errors_count = db.Column(Integer, default=0)
    status = db.Column(String(50), default='running')  # running, completed, failed
    
    def __repr__(self):
        return f'<ScanSession {self.scan_path}>'
