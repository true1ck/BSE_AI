#!/usr/bin/env python3
"""
BSE Announcements Platform - Web Interface
Monitoring and Control Dashboard
"""

import os
import sys
import json
import subprocess
import threading
from datetime import datetime, timedelta
from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_file, flash, redirect, url_for
from sqlalchemy import create_engine, text, func
from sqlalchemy.orm import sessionmaker
import yaml
import logging

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from src.bse_extractor.database.models import Company, Announcement, Entity, AuditLog
from src.bse_extractor.database.connection import DatabaseManager

app = Flask(__name__)
app.secret_key = 'bse_platform_secret_key_2024'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file upload

# Global variables for process tracking
extraction_process = None
extraction_status = {"running": False, "progress": "", "logs": []}

# Load configuration
def load_config():
    config_path = project_root / "config" / "settings.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

config = load_config()

# Database setup
db_manager = DatabaseManager(config)

@app.route('/')
def dashboard():
    """Main dashboard with overview statistics"""
    try:
        with db_manager.get_session() as session:
            # Get statistics
            total_companies = session.query(Company).count()
            total_announcements = session.query(Announcement).count()
            announcements_with_pdfs = session.query(Announcement).filter(
                Announcement.pdf_local_path.isnot(None)
            ).count()
            processed_count = session.query(Announcement).filter(
                Announcement.processed_flag == True
            ).count()
            
            # Recent announcements
            recent_announcements = session.query(Announcement)\
                .order_by(Announcement.announcement_date.desc())\
                .limit(5)\
                .all()
            
            # Recent audit logs
            recent_logs = session.query(AuditLog)\
                .order_by(AuditLog.created_at.desc())\
                .limit(10)\
                .all()
        
        return render_template('enhanced_dashboard.html', 
                             total_companies=total_companies,
                             total_announcements=total_announcements,
                             announcements_with_pdfs=announcements_with_pdfs,
                             processed_count=processed_count,
                             recent_announcements=recent_announcements,
                             recent_logs=recent_logs,
                             extraction_status=extraction_status)
    
    except Exception as e:
        flash(f"Error loading dashboard: {str(e)}", "error")
        return render_template('enhanced_dashboard.html', 
                             total_companies=0,
                             total_announcements=0,
                             announcements_with_pdfs=0,
                             processed_count=0,
                             recent_announcements=[],
                             recent_logs=[],
                             extraction_status=extraction_status)

@app.route('/announcements')
def announcements():
    """Announcements table view with search and pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '')
    company_filter = request.args.get('company', '')
    pdf_filter = request.args.get('pdf_status', '')
    
    try:
        with db_manager.get_session() as session:
            # Base query
            query = session.query(Announcement).join(Company)
            
            # Apply filters
            if search:
                query = query.filter(
                    (Announcement.headline.ilike(f'%{search}%')) |
                    (Announcement.full_text.ilike(f'%{search}%'))
                )
            
            if company_filter:
                query = query.filter(Company.name.ilike(f'%{company_filter}%'))
            
            if pdf_filter == 'downloaded':
                query = query.filter(Announcement.pdf_local_path.isnot(None))
            elif pdf_filter == 'not_downloaded':
                query = query.filter(Announcement.pdf_local_path.is_(None))
            
            # Order by date
            query = query.order_by(Announcement.announcement_date.desc())
            
            # Pagination
            total = query.count()
            announcements_list = query.offset((page - 1) * per_page).limit(per_page).all()
            
            # Get all companies for filter dropdown
            companies = session.query(Company).order_by(Company.name).all()
        
        pagination = {
            'page': page,
            'per_page': per_page,
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'has_prev': page > 1,
            'has_next': page < (total + per_page - 1) // per_page
        }
        
        return render_template('announcements.html',
                             announcements=announcements_list,
                             pagination=pagination,
                             companies=companies,
                             current_search=search,
                             current_company=company_filter,
                             current_pdf_status=pdf_filter)
    
    except Exception as e:
        flash(f"Error loading announcements: {str(e)}", "error")
        return render_template('announcements.html',
                             announcements=[],
                             pagination={},
                             companies=[],
                             current_search=search,
                             current_company=company_filter,
                             current_pdf_status=pdf_filter)

@app.route('/files')
def file_browser():
    """Browse downloaded PDF files"""
    base_path = project_root / "storage" / "pdfs"
    current_path = request.args.get('path', '')
    
    try:
        if current_path:
            full_path = base_path / current_path
        else:
            full_path = base_path
        
        if not full_path.exists():
            flash("Directory not found", "error")
            full_path = base_path
            current_path = ''
        
        # Get directory contents
        items = []
        if full_path.exists():
            for item in full_path.iterdir():
                if item.is_dir():
                    items.append({
                        'name': item.name,
                        'type': 'directory',
                        'path': str(Path(current_path) / item.name).replace('\\', '/'),
                        'size': None,
                        'modified': datetime.fromtimestamp(item.stat().st_mtime)
                    })
                else:
                    items.append({
                        'name': item.name,
                        'type': 'file',
                        'path': str(Path(current_path) / item.name).replace('\\', '/'),
                        'size': item.stat().st_size,
                        'modified': datetime.fromtimestamp(item.stat().st_mtime)
                    })
        
        # Sort: directories first, then files
        items.sort(key=lambda x: (x['type'] == 'file', x['name'].lower()))
        
        # Breadcrumb navigation
        breadcrumb = []
        if current_path:
            parts = current_path.split('/')
            for i, part in enumerate(parts):
                breadcrumb.append({
                    'name': part,
                    'path': '/'.join(parts[:i+1])
                })
        
        return render_template('file_browser.html',
                             items=items,
                             current_path=current_path,
                             breadcrumb=breadcrumb)
    
    except Exception as e:
        flash(f"Error browsing files: {str(e)}", "error")
        return render_template('file_browser.html',
                             items=[],
                             current_path='',
                             breadcrumb=[])

@app.route('/download_file')
def download_file():
    """Download a file from storage"""
    file_path = request.args.get('path')
    if not file_path:
        flash("No file path specified", "error")
        return redirect(url_for('file_browser'))
    
    try:
        base_path = project_root / "storage" / "pdfs"
        full_path = base_path / file_path
        
        if not full_path.exists() or not full_path.is_file():
            flash("File not found", "error")
            return redirect(url_for('file_browser'))
        
        return send_file(str(full_path), as_attachment=True)
    
    except Exception as e:
        flash(f"Error downloading file: {str(e)}", "error")
        return redirect(url_for('file_browser'))

@app.route('/extract')
def extract_form():
    """Form for configuring and running extractions"""
    return render_template('extract_form.html',
                         extraction_status=extraction_status)

@app.route('/run_extraction', methods=['POST'])
def run_extraction():
    """Run BSE extraction with specified parameters"""
    global extraction_process, extraction_status
    
    if extraction_status['running']:
        flash("Extraction already running", "warning")
        return redirect(url_for('extract_form'))
    
    try:
        # Get form parameters
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        extract_only = request.form.get('extract_only') == 'on'
        download_limit = request.form.get('download_limit')
        
        # Build command
        cmd = ['python', 'run.py']
        
        if start_date:
            cmd.extend(['--start-date', start_date])
        if end_date:
            cmd.extend(['--end-date', end_date])
        if extract_only:
            cmd.append('--extract-only')
        if download_limit and download_limit.isdigit():
            cmd.extend(['--download-limit', download_limit])
        
        # Start extraction in background thread
        def run_extraction_thread():
            global extraction_process, extraction_status
            extraction_status['running'] = True
            extraction_status['logs'] = []
            extraction_status['progress'] = "Starting extraction..."
            
            try:
                extraction_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    cwd=str(project_root)
                )
                
                for line in extraction_process.stdout:
                    line = line.strip()
                    if line:
                        extraction_status['logs'].append({
                            'timestamp': datetime.now().isoformat(),
                            'message': line
                        })
                        extraction_status['progress'] = line
                        # Keep only last 100 log entries
                        if len(extraction_status['logs']) > 100:
                            extraction_status['logs'] = extraction_status['logs'][-100:]
                
                extraction_process.wait()
                
            except Exception as e:
                extraction_status['logs'].append({
                    'timestamp': datetime.now().isoformat(),
                    'message': f"Error: {str(e)}"
                })
            finally:
                extraction_status['running'] = False
                extraction_status['progress'] = "Extraction completed"
                extraction_process = None
        
        thread = threading.Thread(target=run_extraction_thread)
        thread.daemon = True
        thread.start()
        
        flash("Extraction started successfully!", "success")
        return redirect(url_for('extract_form'))
    
    except Exception as e:
        flash(f"Error starting extraction: {str(e)}", "error")
        return redirect(url_for('extract_form'))

@app.route('/api/extraction_status')
def extraction_status_api():
    """API endpoint for extraction status"""
    return jsonify(extraction_status)

@app.route('/api/stats')
def stats_api():
    """API endpoint for comprehensive dashboard statistics"""
    try:
        with db_manager.get_session() as session:
            # Get counts
            announcements_count = session.query(Announcement).count()
            companies_count = session.query(Company).count()
            audit_logs_count = session.query(AuditLog).count()
            entities_count = session.query(Entity).count()
            
            # Get processed vs unprocessed
            processed_count = session.query(Announcement).filter(
                Announcement.processed_flag == True
            ).count()
            
            # Get PDFs with files
            with_pdfs = session.query(Announcement).filter(
                Announcement.pdf_local_path.isnot(None)
            ).count()
            
            # Calculate storage size
            pdf_base_path = Path(config['storage']['pdf_base_path'])
            total_size = 0
            if pdf_base_path.exists():
                pdf_files = list(pdf_base_path.rglob('*.pdf'))
                total_size = sum(f.stat().st_size for f in pdf_files if f.exists())
            
            stats = {
                'announcements_total': announcements_count,
                'companies_total': companies_count,
                'audit_logs_total': audit_logs_count,
                'entities_total': entities_count,
                'announcements_processed': processed_count,
                'announcements_with_pdfs': with_pdfs,
                'storage_size_mb': round(total_size / (1024 * 1024), 2),
                'processing_rate': round((processed_count / announcements_count * 100), 1) if announcements_count > 0 else 0,
                'recent_extractions': session.query(AuditLog).filter(
                    AuditLog.created_at >= datetime.now() - timedelta(days=1)
                ).count()
            }
            
        return jsonify(stats)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/announcements')
def api_announcements():
    """Get announcements data for table with enhanced features"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        with db_manager.get_session() as session:
            # Query with pagination
            query = session.query(Announcement).join(Company).order_by(
                Announcement.created_at.desc()
            )
            
            total = query.count()
            announcements = query.offset((page - 1) * per_page).limit(per_page).all()
            
            # Format data for frontend
            data = []
            for ann in announcements:
                # Check if PDF file exists
                pdf_exists = False
                pdf_size = 0
                if ann.pdf_local_path:
                    pdf_path = Path(ann.pdf_local_path)
                    pdf_exists = pdf_path.exists()
                    if pdf_exists:
                        pdf_size = pdf_path.stat().st_size
                
                data.append({
                    'id': ann.announcement_id,
                    'company_name': ann.company.name,
                    'bse_code': ann.company.bse_code,
                    'headline': ann.headline or 'No headline',
                    'category': ann.category,
                    'subcategory': ann.subcategory,
                    'announcement_date': ann.announcement_date.strftime('%Y-%m-%d') if ann.announcement_date else None,
                    'created_at': ann.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'pdf_url': ann.pdf_url,
                    'pdf_local_path': ann.pdf_local_path,
                    'pdf_exists': pdf_exists,
                    'pdf_size': pdf_size,
                    'file_size_mb': round(pdf_size / (1024 * 1024), 2) if pdf_size > 0 else 0,
                    'processed': ann.processed_flag,
                    'impact_score': ann.impact_score or 0
                })
            
            return jsonify({
                'data': data,
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': (total + per_page - 1) // per_page
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/chart-data')
def api_chart_data():
    """Get data for charts"""
    try:
        with db_manager.get_session() as session:
            # Announcements by status
            status_data = session.query(
                Announcement.processed_flag,
                func.count(Announcement.announcement_id).label('count')
            ).group_by(Announcement.processed_flag).all()
            
            status_chart = {
                'processed': 0,
                'unprocessed': 0
            }
            for status, count in status_data:
                if status:
                    status_chart['processed'] = count
                else:
                    status_chart['unprocessed'] = count
            
            # Announcements by category
            category_data = session.query(
                Announcement.category,
                func.count(Announcement.announcement_id).label('count')
            ).group_by(Announcement.category).all()
            
            category_chart = [
                {'category': cat or 'Unknown', 'count': count}
                for cat, count in category_data
            ]
            
            # Companies with most announcements
            company_data = session.query(
                Company.name,
                func.count(Announcement.announcement_id).label('count')
            ).join(Announcement).group_by(Company.company_id, Company.name).order_by(
                text('count DESC')
            ).limit(10).all()
            
            company_chart = [
                {'company': name[:30] + ('...' if len(name) > 30 else ''), 'count': count}
                for name, count in company_data
            ]
            
            return jsonify({
                'status_distribution': status_chart,
                'category_distribution': category_chart,
                'top_companies': company_chart
            })
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/pdf/<int:announcement_id>')
def view_pdf(announcement_id):
    """Serve PDF files for viewing in browser"""
    try:
        with db_manager.get_session() as session:
            announcement = session.query(Announcement).filter(
                Announcement.announcement_id == announcement_id
            ).first()
            
            if not announcement or not announcement.pdf_local_path:
                flash("PDF not found", "error")
                return redirect(url_for('dashboard'))
            
            pdf_path = Path(announcement.pdf_local_path)
            if not pdf_path.exists():
                flash("PDF file not found on disk", "error")
                return redirect(url_for('dashboard'))
            
            return send_file(
                str(pdf_path.absolute()),
                mimetype='application/pdf',
                as_attachment=False,
                download_name=f"announcement_{announcement_id}.pdf"
            )
            
    except Exception as e:
        flash(f"Error serving PDF: {str(e)}", "error")
        return redirect(url_for('dashboard'))

@app.route('/logs')
def view_logs():
    """View application logs"""
    try:
        log_file = project_root / "logs" / "bse_extractor.log"
        logs = []
        
        if log_file.exists():
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                # Get last 200 lines
                for line in lines[-200:]:
                    if line.strip():
                        logs.append(line.strip())
        
        return render_template('logs.html', logs=logs)
    
    except Exception as e:
        flash(f"Error reading logs: {str(e)}", "error")
        return render_template('logs.html', logs=[])

if __name__ == '__main__':
    # Ensure directories exist
    (project_root / "logs").mkdir(exist_ok=True)
    (project_root / "storage" / "pdfs").mkdir(parents=True, exist_ok=True)
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("🚀 Starting Enhanced BSE Platform Web Interface...")
    print(f"📊 Enhanced Dashboard: http://localhost:5000")
    print(f"📋 Announcements: http://localhost:5000/announcements")
    print(f"📁 Files: http://localhost:5000/files")
    print(f"⚙️  Extract: http://localhost:5000/extract")
    print(f"📄 PDF Viewer: http://localhost:5000/pdf/<announcement_id>")
    print(f"📈 Real-time Charts & Statistics included")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
