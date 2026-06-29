import json
from collections import Counter
from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file, Response
from flask_login import login_required, current_user
from sqlalchemy import func, desc
from app.database import db
from models import Candidate, Skill, Resume, User
from models.skill import candidate_skills
from services.pdf_generator import generate_candidate_pdf
from services.export_service import export_candidates_to_csv

web_bp = Blueprint('web', __name__)

@web_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('web.dashboard'))
    return redirect(url_for('auth.login'))

@web_bp.route('/dashboard')
@login_required
def dashboard():
    # Basic Stats
    total_resumes = Resume.query.count()
    total_candidates = Candidate.query.count()
    avg_exp = db.session.query(func.avg(Candidate.experience_years)).scalar() or 0.0
    avg_exp = round(avg_exp, 1)

    # Top Skills (Aggregation)
    top_skills_query = db.session.query(
        Skill.skill_name, 
        func.count(candidate_skills.c.candidate_id).label('count')
    ).join(candidate_skills, Skill.id == candidate_skills.c.skill_id)\
     .group_by(Skill.skill_name)\
     .order_by(desc('count'))\
     .limit(10).all()

    skill_labels = [s[0] for s in top_skills_query]
    skill_counts = [s[1] for s in top_skills_query]

    # Recent Uploads (limit 5)
    recent_uploads = Resume.query.order_by(Resume.upload_date.desc()).limit(5).all()

    # Education Distribution Chart Data
    candidates = Candidate.query.all()
    edu_counter = Counter()
    for c in candidates:
        if c.education:
            try:
                edu = json.loads(c.education)
                deg = edu.get('degree', 'Not Specified').upper().strip()
                if 'B.TECH' in deg or 'BTECH' in deg:
                    deg_norm = 'B.Tech'
                elif 'M.TECH' in deg or 'MTECH' in deg:
                    deg_norm = 'M.Tech'
                elif 'B.S' in deg or 'BSC' in deg or 'BACHELOR' in deg:
                    deg_norm = 'Bachelor'
                elif 'M.S' in deg or 'MSC' in deg or 'MASTER' in deg:
                    deg_norm = 'Master'
                elif 'PHD' in deg or 'PH.D' in deg:
                    deg_norm = 'Ph.D.'
                elif 'MBA' in deg:
                    deg_norm = 'MBA'
                elif deg == '' or 'NOT SPECIFIED' in deg:
                    deg_norm = 'Not Specified'
                else:
                    deg_norm = 'Other'
                edu_counter[deg_norm] += 1
            except Exception:
                edu_counter['Other'] += 1
        else:
            edu_counter['Not Specified'] += 1

    edu_labels = list(edu_counter.keys())
    edu_counts = list(edu_counter.values())

    # Experience Distribution Chart Data
    exp_counter = Counter({'0-2 Years': 0, '2-5 Years': 0, '5-10 Years': 0, '10+ Years': 0})
    for c in candidates:
        exp = c.experience_years or 0.0
        if exp < 2:
            exp_counter['0-2 Years'] += 1
        elif exp < 5:
            exp_counter['2-5 Years'] += 1
        elif exp < 10:
            exp_counter['5-10 Years'] += 1
        else:
            exp_counter['10+ Years'] += 1

    exp_labels = list(exp_counter.keys())
    exp_counts = list(exp_counter.values())

    return render_template(
        'dashboard.html',
        total_resumes=total_resumes,
        total_candidates=total_candidates,
        avg_exp=avg_exp,
        recent_uploads=recent_uploads,
        skill_labels=json.dumps(skill_labels),
        skill_counts=json.dumps(skill_counts),
        edu_labels=json.dumps(edu_labels),
        edu_counts=json.dumps(edu_counts),
        exp_labels=json.dumps(exp_labels),
        exp_counts=json.dumps(exp_counts)
    )

@web_bp.route('/upload')
@login_required
def upload():
    return render_template('upload.html')

@web_bp.route('/search')
@login_required
def search_page():
    # Fetch parameters for filter pre-population or server rendering
    name_query = request.args.get('name', '').strip()
    skill_query = request.args.get('skill', '').strip()
    degree_query = request.args.get('degree', '').strip()
    exp_query = request.args.get('experience', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Candidate.query

    # Apply Name filter
    if name_query:
        query = query.filter(Candidate.name.ilike(f'%{name_query}%'))

    # Apply Skill filter
    if skill_query:
        query = query.filter(Candidate.skills.any(Skill.skill_name.ilike(f'%{skill_query}%')))

    # Apply Degree filter (matching education text block)
    if degree_query:
        query = query.filter(Candidate.education.ilike(f'%{degree_query}%'))

    # Apply Experience filter
    if exp_query:
        try:
            exp_val = float(exp_query)
            query = query.filter(Candidate.experience_years >= exp_val)
        except ValueError:
            pass

    # Pagination
    pagination = query.order_by(Candidate.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    candidates = pagination.items

    return render_template(
        'search.html',
        candidates=candidates,
        pagination=pagination,
        name_query=name_query,
        skill_query=skill_query,
        degree_query=degree_query,
        exp_query=exp_query
    )

@web_bp.route('/candidate/<int:candidate_id>')
@login_required
def candidate_profile(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    # Parse education JSON for formatted view
    edu = {}
    if candidate.education:
        try:
            edu = json.loads(candidate.education)
        except Exception:
            edu = {"degree": candidate.education}
            
    # Load resume associated
    resume = Resume.query.filter_by(candidate_id=candidate.id).first()
    
    return render_template('candidate_profile.html', candidate=candidate, edu=edu, resume=resume)

@web_bp.route('/candidate/<int:candidate_id>/edit', methods=['GET'])
@login_required
def candidate_edit(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    edu = {}
    if candidate.education:
        try:
            edu = json.loads(candidate.education)
        except Exception:
            edu = {"degree": candidate.education}
    return render_template('candidate_edit.html', candidate=candidate, edu=edu)

@web_bp.route('/candidate/<int:candidate_id>/download-pdf')
@login_required
def download_pdf(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    pdf_bytes = generate_candidate_pdf(candidate)
    
    # Safe file name
    safe_name = "".join([c if c.isalnum() else "_" for c in candidate.name])
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"candidate_{safe_name}.pdf"
    )

@web_bp.route('/export-csv')
@login_required
def export_csv():
    candidates = Candidate.query.all()
    csv_data = export_candidates_to_csv(candidates)
    
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=candidates_export.csv"}
    )
