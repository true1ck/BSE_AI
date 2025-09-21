#!/usr/bin/env python3
"""
BSE Announcements Dashboard - Web Application
A Flask web dashboard to visualize BSE announcements data and linked PDFs
"""

import sys
import os
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, jsonify, send_file, request, url_for
import json

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from bse_extractor.utils.config_manager import load_config
from bse_extractor.database.connection import DatabaseManager

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'bse_dashboard_secret_key'

# Global variables
db_manager = None
config = None

def init_app():
    """Initialize the application with database connection"""
    global db_manager, config
    
    config = load_config()
    db_manager = DatabaseManager(config.to_dict())
    
    print("✅ BSE Dashboard initialized successfully!")
    print(f"🌐 Database: {config.to_dict()['database']['name']}")
    print(f"📁 PDF Storage: {config.to_dict()['storage']['pdf_base_path']}")

@app.route('/')
def dashboard():
    """Main dashboard page"""
    return render_template('dashboard.html')

@app.route('/api/stats')
def api_stats():
    """Get overall statistics"""
    try:
        with db_manager.get_session() as session:
            from bse_extractor.database.models import Announcement, Company, AuditLog, Entity
            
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
            pdf_base_path = Path(config.to_dict()['storage']['pdf_base_path'])
            total_size = 0
            if pdf_base_path.exists():
                pdf_files = list(pdf_base_path.rglob('*.pdf'))
                total_size = sum(f.stat().st_size for f in pdf_files if f.exists())
            
            return jsonify({
                'announcements_total': announcements_count,
                'companies_total': companies_count,
                'audit_logs_total': audit_logs_count,
                'entities_total': entities_count,
                'announcements_processed': processed_count,
                'announcements_with_pdfs': with_pdfs,
                'storage_size_mb': round(total_size / (1024 * 1024), 2),
                'processing_rate': round((processed_count / announcements_count * 100), 1) if announcements_count > 0 else 0
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/announcements')
def api_announcements():
    """Get announcements data for table"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        with db_manager.get_session() as session:
            from bse_extractor.database.models import Announcement, Company
            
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

@app.route('/api/companies')
def api_companies():
    """Get companies data"""
    try:
        with db_manager.get_session() as session:
            from bse_extractor.database.models import Company, Announcement
            
            companies = session.query(Company).all()
            
            data = []
            for company in companies:
                # Count announcements for this company
                ann_count = session.query(Announcement).filter(
                    Announcement.company_id == company.company_id
                ).count()
                
                data.append({
                    'id': company.company_id,
                    'name': company.name,
                    'bse_code': company.bse_code,
                    'sector': company.sector,
                    'industry': company.industry,
                    'announcements_count': ann_count,
                    'created_at': company.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })
            
            return jsonify({'data': data})
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/recent-activity')
def api_recent_activity():
    """Get recent audit log activity"""
    try:
        with db_manager.get_session() as session:
            from bse_extractor.database.models import AuditLog, Announcement, Company
            
            # Get recent audit logs with announcement details
            recent_logs = session.query(AuditLog).join(Announcement).join(Company).order_by(
                AuditLog.created_at.desc()
            ).limit(20).all()
            
            data = []
            for log in recent_logs:
                data.append({
                    'id': log.log_id,
                    'company_name': log.announcement.company.name,
                    'status': log.status,
                    'message': log.message[:100] + '...' if len(log.message or '') > 100 else log.message,
                    'created_at': log.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'processing_time': log.processing_time_seconds
                })
            
            return jsonify({'data': data})
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/pdf/<int:announcement_id>')
def view_pdf(announcement_id):
    """Serve PDF files"""
    try:
        with db_manager.get_session() as session:
            from bse_extractor.database.models import Announcement
            
            announcement = session.query(Announcement).filter(
                Announcement.announcement_id == announcement_id
            ).first()
            
            if not announcement or not announcement.pdf_local_path:
                return "PDF not found", 404
            
            pdf_path = Path(announcement.pdf_local_path)
            if not pdf_path.exists():
                return "PDF file not found on disk", 404
            
            return send_file(
                str(pdf_path.absolute()),
                mimetype='application/pdf',
                as_attachment=False,
                download_name=f"announcement_{announcement_id}.pdf"
            )
            
    except Exception as e:
        return f"Error serving PDF: {str(e)}", 500

@app.route('/api/chart-data')
def api_chart_data():
    """Get data for charts"""
    try:
        with db_manager.get_session() as session:
            from bse_extractor.database.models import Announcement, Company
            from sqlalchemy import func, text
            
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

# Create templates directory and HTML template
def create_template():
    """Create the HTML template for dashboard"""
    templates_dir = Path('templates')
    templates_dir.mkdir(exist_ok=True)
    
    html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BSE Announcements Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; }
        
        .header { background: #2c3e50; color: white; padding: 1rem 2rem; }
        .header h1 { font-size: 1.5rem; }
        .header p { opacity: 0.8; margin-top: 0.5rem; }
        
        .container { max-width: 1400px; margin: 0 auto; padding: 2rem; }
        
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
        .stat-card { background: white; padding: 1.5rem; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .stat-card h3 { color: #2c3e50; font-size: 2rem; margin-bottom: 0.5rem; }
        .stat-card p { color: #7f8c8d; font-size: 0.9rem; }
        
        .charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; margin-bottom: 2rem; }
        .chart-card { background: white; padding: 1.5rem; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .chart-card h3 { margin-bottom: 1rem; color: #2c3e50; }
        
        .data-section { background: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .data-header { padding: 1.5rem; border-bottom: 1px solid #ecf0f1; }
        .data-header h3 { color: #2c3e50; margin-bottom: 0.5rem; }
        
        .table-container { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 1rem; text-align: left; border-bottom: 1px solid #ecf0f1; }
        th { background: #f8f9fa; font-weight: 600; color: #2c3e50; }
        tr:hover { background: #f8f9fa; }
        
        .status-badge { padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.8rem; font-weight: 500; }
        .status-processed { background: #d4edda; color: #155724; }
        .status-unprocessed { background: #f8d7da; color: #721c24; }
        
        .pdf-link { color: #3498db; text-decoration: none; }
        .pdf-link:hover { text-decoration: underline; }
        .pdf-exists { color: #27ae60; }
        .pdf-missing { color: #e74c3c; }
        
        .pagination { padding: 1rem; text-align: center; }
        .pagination button { margin: 0 0.25rem; padding: 0.5rem 1rem; border: 1px solid #ddd; background: white; cursor: pointer; }
        .pagination button:hover { background: #f8f9fa; }
        .pagination button.active { background: #3498db; color: white; border-color: #3498db; }
        
        .loading { text-align: center; padding: 2rem; color: #7f8c8d; }
        .error { background: #f8d7da; color: #721c24; padding: 1rem; border-radius: 4px; margin: 1rem 0; }
        
        .activity-item { padding: 0.75rem; border-bottom: 1px solid #ecf0f1; }
        .activity-item:last-child { border-bottom: none; }
        .activity-time { font-size: 0.8rem; color: #7f8c8d; }
        .activity-message { margin-top: 0.25rem; }
        
        .refresh-btn { background: #3498db; color: white; border: none; padding: 0.5rem 1rem; border-radius: 4px; cursor: pointer; }
        .refresh-btn:hover { background: #2980b9; }
        
        @media (max-width: 768px) {
            .charts-grid { grid-template-columns: 1fr; }
            .container { padding: 1rem; }
            table { font-size: 0.9rem; }
            th, td { padding: 0.5rem; }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🏛️ BSE Announcements Dashboard</h1>
        <p>Real-time visualization of BSE announcements data and linked PDFs</p>
    </div>
    
    <div class="container">
        <!-- Statistics Cards -->
        <div class="stats-grid">
            <div class="stat-card">
                <h3 id="total-announcements">-</h3>
                <p>Total Announcements</p>
            </div>
            <div class="stat-card">
                <h3 id="total-companies">-</h3>
                <p>Companies</p>
            </div>
            <div class="stat-card">
                <h3 id="processed-rate">-</h3>
                <p>Processing Rate</p>
            </div>
            <div class="stat-card">
                <h3 id="storage-size">-</h3>
                <p>PDF Storage Size</p>
            </div>
        </div>
        
        <!-- Charts -->
        <div class="charts-grid">
            <div class="chart-card">
                <h3>Processing Status</h3>
                <canvas id="statusChart" width="400" height="300"></canvas>
            </div>
            <div class="chart-card">
                <h3>Top Companies</h3>
                <canvas id="companyChart" width="400" height="300"></canvas>
            </div>
        </div>
        
        <!-- Announcements Table -->
        <div class="data-section">
            <div class="data-header">
                <h3>📋 Recent Announcements</h3>
                <button class="refresh-btn" onclick="loadData()">🔄 Refresh</button>
            </div>
            <div class="table-container">
                <table id="announcements-table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Company</th>
                            <th>Headline</th>
                            <th>Category</th>
                            <th>PDF</th>
                            <th>Size</th>
                            <th>Status</th>
                            <th>Date</th>
                        </tr>
                    </thead>
                    <tbody id="announcements-tbody">
                        <tr><td colspan="8" class="loading">Loading...</td></tr>
                    </tbody>
                </table>
            </div>
            <div class="pagination" id="pagination"></div>
        </div>
    </div>

    <script>
        let currentPage = 1;
        let statusChart, companyChart;
        
        // Load initial data
        document.addEventListener('DOMContentLoaded', function() {
            loadData();
            loadCharts();
        });
        
        async function loadData() {
            try {
                // Load statistics
                const statsResponse = await fetch('/api/stats');
                const stats = await statsResponse.json();
                
                document.getElementById('total-announcements').textContent = stats.announcements_total || 0;
                document.getElementById('total-companies').textContent = stats.companies_total || 0;
                document.getElementById('processed-rate').textContent = (stats.processing_rate || 0) + '%';
                document.getElementById('storage-size').textContent = (stats.storage_size_mb || 0) + ' MB';
                
                // Load announcements
                await loadAnnouncements(currentPage);
                
            } catch (error) {
                console.error('Error loading data:', error);
                showError('Failed to load dashboard data');
            }
        }
        
        async function loadAnnouncements(page = 1) {
            try {
                const response = await fetch(`/api/announcements?page=${page}&per_page=10`);
                const data = await response.json();
                
                const tbody = document.getElementById('announcements-tbody');
                tbody.innerHTML = '';
                
                data.data.forEach(ann => {
                    const row = document.createElement('tr');
                    row.innerHTML = `
                        <td>${ann.id}</td>
                        <td><strong>${ann.company_name}</strong><br><small>${ann.bse_code}</small></td>
                        <td>${ann.headline.substring(0, 50)}${ann.headline.length > 50 ? '...' : ''}</td>
                        <td><small>${ann.category}<br>${ann.subcategory}</small></td>
                        <td>
                            ${ann.pdf_exists ? 
                                `<a href="/pdf/${ann.id}" target="_blank" class="pdf-link">📄 View PDF</a>` : 
                                '<span class="pdf-missing">❌ Missing</span>'
                            }
                        </td>
                        <td>${ann.file_size_mb} MB</td>
                        <td>
                            <span class="status-badge ${ann.processed ? 'status-processed' : 'status-unprocessed'}">
                                ${ann.processed ? '✅ Processed' : '⏳ Pending'}
                            </span>
                        </td>
                        <td><small>${ann.created_at}</small></td>
                    `;
                    tbody.appendChild(row);
                });
                
                // Update pagination
                updatePagination(data.page, data.pages);
                
            } catch (error) {
                console.error('Error loading announcements:', error);
                showError('Failed to load announcements');
            }
        }
        
        async function loadCharts() {
            try {
                const response = await fetch('/api/chart-data');
                const data = await response.json();
                
                // Status Chart
                const statusCtx = document.getElementById('statusChart').getContext('2d');
                if (statusChart) statusChart.destroy();
                statusChart = new Chart(statusCtx, {
                    type: 'doughnut',
                    data: {
                        labels: ['Processed', 'Unprocessed'],
                        datasets: [{
                            data: [data.status_distribution.processed, data.status_distribution.unprocessed],
                            backgroundColor: ['#27ae60', '#e74c3c']
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: { position: 'bottom' }
                        }
                    }
                });
                
                // Company Chart
                const companyCtx = document.getElementById('companyChart').getContext('2d');
                if (companyChart) companyChart.destroy();
                companyChart = new Chart(companyCtx, {
                    type: 'bar',
                    data: {
                        labels: data.top_companies.map(c => c.company),
                        datasets: [{
                            label: 'Announcements',
                            data: data.top_companies.map(c => c.count),
                            backgroundColor: '#3498db'
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            y: { beginAtZero: true }
                        }
                    }
                });
                
            } catch (error) {
                console.error('Error loading charts:', error);
            }
        }
        
        function updatePagination(currentPage, totalPages) {
            const pagination = document.getElementById('pagination');
            pagination.innerHTML = '';
            
            for (let i = 1; i <= totalPages; i++) {
                const button = document.createElement('button');
                button.textContent = i;
                button.className = i === currentPage ? 'active' : '';
                button.onclick = () => {
                    window.currentPage = i;
                    loadAnnouncements(i);
                };
                pagination.appendChild(button);
            }
        }
        
        function showError(message) {
            const container = document.querySelector('.container');
            const error = document.createElement('div');
            error.className = 'error';
            error.textContent = message;
            container.insertBefore(error, container.firstChild);
            setTimeout(() => error.remove(), 5000);
        }
        
        // Auto-refresh every 30 seconds
        setInterval(loadData, 30000);
    </script>
</body>
</html>'''
    
    (templates_dir / 'dashboard.html').write_text(html_content, encoding='utf-8')

if __name__ == '__main__':
    try:
        # Initialize the application
        init_app()
        
        # Create template
        create_template()
        
        print("\n🚀 Starting BSE Dashboard...")
        print("📊 Dashboard URL: http://localhost:5000")
        print("🔄 Auto-refresh: Every 30 seconds")
        print("📱 Features: Data visualization, PDF viewing, Real-time stats")
        print("\n⚡ Press Ctrl+C to stop\n")
        
        # Run the Flask app
        app.run(host='0.0.0.0', port=5000, debug=False)
        
    except KeyboardInterrupt:
        print("\n👋 Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error starting dashboard: {e}")
    finally:
        if db_manager:
            db_manager.close()
            print("🔒 Database connection closed")
