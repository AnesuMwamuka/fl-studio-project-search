import os
import logging
from datetime import datetime
from flask import render_template, request, redirect, url_for, flash, jsonify
from sqlalchemy import or_, func, desc

from app import app, db
from models import Project, ProjectPlugin, ProjectSample, ScanSession
from scanner import scanner
from audio_fingerprint import fingerprinter

logger = logging.getLogger(__name__)

@app.route('/')
def index():
    """Main dashboard"""
    # Get statistics
    total_projects = Project.query.count()
    parsed_projects = Project.query.filter_by(is_parsed=True).count()
    total_samples = ProjectSample.query.count()
    total_plugins = ProjectPlugin.query.count()
    
    # Recent scans
    recent_scans = ScanSession.query.order_by(desc(ScanSession.start_time)).limit(5).all()
    
    stats = {
        'total_projects': total_projects,
        'parsed_projects': parsed_projects,
        'total_samples': total_samples,
        'total_plugins': total_plugins,
        'parse_success_rate': round((parsed_projects / total_projects * 100) if total_projects > 0 else 0, 1)
    }
    
    return render_template('index.html', stats=stats, recent_scans=recent_scans)

@app.route('/search')
def search():
    """Search interface"""
    return render_template('search.html')

@app.route('/search/results')
def search_results():
    """Search results"""
    query = request.args.get('q', '').strip()
    search_type = request.args.get('type', 'all')
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    if not query:
        flash('Please enter a search query', 'warning')
        return redirect(url_for('search'))
    
    results = []
    
    if search_type in ['all', 'projects']:
        # Search projects
        project_results = Project.query.filter(
            or_(
                Project.title.ilike(f'%{query}%'),
                Project.artist.ilike(f'%{query}%'),
                Project.filename.ilike(f'%{query}%'),
                Project.genre.ilike(f'%{query}%')
            )
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        for project in project_results.items:
            results.append({
                'type': 'project',
                'project': project,
                'title': project.title or project.filename,
                'description': f"Artist: {project.artist}, BPM: {project.bpm}, Genre: {project.genre}",
                'filepath': project.filepath
            })
    
    if search_type in ['all', 'plugins']:
        # Search plugins
        plugin_results = ProjectPlugin.query.filter(
            ProjectPlugin.plugin_name.ilike(f'%{query}%')
        ).join(Project).limit(per_page).all()
        
        for plugin in plugin_results:
            results.append({
                'type': 'plugin',
                'project': plugin.project,
                'title': plugin.plugin_name,
                'description': f"Used in: {plugin.project.title or plugin.project.filename}",
                'filepath': plugin.project.filepath,
                'plugin': plugin
            })
    
    if search_type in ['all', 'samples']:
        # Search samples
        sample_results = ProjectSample.query.filter(
            or_(
                ProjectSample.sample_name.ilike(f'%{query}%'),
                ProjectSample.sample_path.ilike(f'%{query}%')
            )
        ).join(Project).limit(per_page).all()
        
        for sample in sample_results:
            results.append({
                'type': 'sample',
                'project': sample.project,
                'title': sample.sample_name,
                'description': f"Used in: {sample.project.title or sample.project.filename}",
                'filepath': sample.project.filepath,
                'sample': sample
            })
    
    return render_template('results.html', 
                         results=results, 
                         query=query, 
                         search_type=search_type,
                         total_results=len(results))

@app.route('/search/similar')
def search_similar():
    """Search for similar audio samples"""
    sample_path = request.args.get('sample_path', '').strip()
    threshold = request.args.get('threshold', 0.7, type=float)
    
    if not sample_path:
        flash('Please provide a sample path', 'warning')
        return redirect(url_for('search'))
    
    if not os.path.exists(sample_path):
        flash('Sample file not found', 'error')
        return redirect(url_for('search'))
    
    try:
        # Generate fingerprint for target sample
        target_fingerprint = fingerprinter.generate_fingerprint(sample_path)
        
        if not target_fingerprint:
            flash('Could not generate audio fingerprint', 'error')
            return redirect(url_for('search'))
        
        # Get all samples with fingerprints
        samples_with_fingerprints = db.session.query(
            ProjectSample.id, ProjectSample.fingerprint_data
        ).filter(
            ProjectSample.fingerprint_data.isnot(None)
        ).all()
        
        # Find similar samples
        similar_samples = fingerprinter.find_similar_samples(
            target_fingerprint, samples_with_fingerprints, threshold
        )
        
        # Get full sample data
        results = []
        for sample_id, similarity in similar_samples:
            sample = ProjectSample.query.get(sample_id)
            if sample:
                results.append({
                    'type': 'similar_sample',
                    'project': sample.project,
                    'title': sample.sample_name,
                    'description': f"Similarity: {similarity:.1%} - Used in: {sample.project.title or sample.project.filename}",
                    'filepath': sample.project.filepath,
                    'sample': sample,
                    'similarity': similarity
                })
        
        return render_template('results.html', 
                             results=results, 
                             query=f"Similar to: {os.path.basename(sample_path)}", 
                             search_type='similar',
                             total_results=len(results))
    
    except Exception as e:
        logger.error(f"Error in similarity search: {e}")
        flash('Error performing similarity search', 'error')
        return redirect(url_for('search'))

@app.route('/scan')
def scan():
    """Scan interface"""
    return render_template('scan.html')

@app.route('/scan/start', methods=['POST'])
def start_scan():
    """Start directory scan"""
    scan_path = request.form.get('scan_path', '').strip()
    recursive = request.form.get('recursive') == 'on'
    
    if not scan_path:
        flash('Please provide a scan path', 'warning')
        return redirect(url_for('scan'))
    
    if not os.path.exists(scan_path):
        flash('Scan path does not exist', 'error')
        return redirect(url_for('scan'))
    
    try:
        # Start scan in background (simplified - in production use Celery)
        scan_session = scanner.scan_directory(scan_path, recursive)
        flash(f'Scan completed! Found {scan_session.projects_found} projects, parsed {scan_session.projects_parsed}', 'success')
        
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        flash(f'Scan failed: {str(e)}', 'error')
    
    return redirect(url_for('scan'))

@app.route('/api/scan/progress')
def scan_progress():
    """Get scan progress (for AJAX updates)"""
    progress = scanner.get_scan_progress()
    return jsonify(progress or {})

@app.route('/projects')
def projects():
    """List all projects"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    projects = Project.query.order_by(desc(Project.created_date)).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('projects.html', projects=projects)

@app.route('/demo/create-sample-data')
def create_demo_data():
    """Create some sample data for demonstration"""
    try:
        # Only create demo data if no projects exist
        if Project.query.count() > 0:
            flash('Demo data already exists or projects have been scanned', 'info')
            return redirect(url_for('index'))
        
        # Create sample projects
        demo_projects = [
            {
                'filename': 'summer_vibes.flp',
                'filepath': '/demo/projects/summer_vibes.flp',
                'title': 'Summer Vibes',
                'artist': 'Demo Producer',
                'genre': 'House',
                'bpm': 124.0,
                'file_size': 2048000,
                'is_parsed': True
            },
            {
                'filename': 'trap_beat.flp',
                'filepath': '/demo/projects/trap_beat.flp',
                'title': 'Dark Trap Beat',
                'artist': 'Beat Maker',
                'genre': 'Trap',
                'bpm': 140.0,
                'file_size': 3072000,
                'is_parsed': True
            },
            {
                'filename': 'ambient_dream.flp',
                'filepath': '/demo/projects/ambient_dream.flp',
                'title': 'Ambient Dreams',
                'artist': 'Soundscape Artist',
                'genre': 'Ambient',
                'bpm': 90.0,
                'file_size': 4096000,
                'is_parsed': True
            }
        ]
        
        for project_data in demo_projects:
            project = Project(**project_data)
            db.session.add(project)
            db.session.flush()
            
            # Add sample plugins
            plugins = [
                {'plugin_name': 'Serum', 'plugin_type': 'VST3', 'preset_name': 'Pluck Lead'},
                {'plugin_name': 'Kick 2', 'plugin_type': 'VST3', 'preset_name': 'Hard Kick'},
                {'plugin_name': 'Sylenth1', 'plugin_type': 'VST3', 'preset_name': 'Saw Wave'}
            ]
            
            for i, plugin_data in enumerate(plugins):
                plugin = ProjectPlugin(
                    project_id=project.id,
                    plugin_name=plugin_data['plugin_name'],
                    plugin_type=plugin_data['plugin_type'],
                    preset_name=plugin_data['preset_name'],
                    channel_number=i + 1
                )
                db.session.add(plugin)
            
            # Add sample audio files
            samples = [
                {'sample_name': 'kick.wav', 'sample_type': 'wav', 'is_loop': False},
                {'sample_name': 'snare.wav', 'sample_type': 'wav', 'is_loop': False},
                {'sample_name': 'melody_loop.wav', 'sample_type': 'wav', 'is_loop': True}
            ]
            
            for i, sample_data in enumerate(samples):
                sample = ProjectSample(
                    project_id=project.id,
                    sample_name=sample_data['sample_name'],
                    sample_type=sample_data['sample_type'],
                    is_loop=sample_data['is_loop'],
                    channel_number=i + 1,
                    sample_path=f'/demo/samples/{sample_data["sample_name"]}'
                )
                db.session.add(sample)
        
        # Create a demo scan session
        scan_session = ScanSession(
            scan_path='/demo/projects',
            projects_found=len(demo_projects),
            projects_parsed=len(demo_projects),
            errors_count=0,
            status='completed',
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow()
        )
        db.session.add(scan_session)
        
        db.session.commit()
        
        flash(f'Created {len(demo_projects)} demo projects with plugins and samples!', 'success')
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to create demo data: {e}")
        flash('Failed to create demo data', 'error')
    
    return redirect(url_for('index'))

@app.route('/project/<int:project_id>')
def project_detail(project_id):
    """Project detail view"""
    project = Project.query.get_or_404(project_id)
    return render_template('project_detail.html', project=project)

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500
