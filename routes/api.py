import os
import json
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from app.database import db, limiter
from models import Candidate, Skill, Resume
from services.queue_service import queue_parse_resume

api_bp = Blueprint('api', __name__, url_prefix='/api')

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in {'pdf', 'docx', 'doc'}

@api_bp.route('/upload', methods=['POST'])
@limiter.limit("20 per minute")
def upload_resume():
    """
    POST /api/upload
    Uploads resumes (multiple allowed) and triggers background parsing.
    """
    if 'files' not in request.files and 'file' not in request.files:
        return jsonify({"error": "No file part in request"}), 400
        
    uploaded_files = request.files.getlist('files') or request.files.getlist('file')
    results = []
    
    for file in uploaded_files:
        if file.filename == '':
            continue
            
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            
            # Save the file temporarily
            file.save(filepath)
            
            # Create a Resume record first (marked as unparsed/processing)
            resume = Resume(
                original_filename=filename,
                parsed_text="Processing..."
            )
            db.session.add(resume)
            db.session.commit()
            
            # Queue background task
            queue_parse_resume(current_app._get_current_object(), resume.id, filepath)
            
            results.append({
                "filename": filename,
                "resume_id": resume.id,
                "status": "processing"
            })
        else:
            results.append({
                "filename": file.filename,
                "error": "File type not supported"
            })
            
    return jsonify({
        "message": "Upload request processed",
        "results": results
    }), 202

@api_bp.route('/candidates', methods=['GET'])
def get_candidates():
    """
    GET /api/candidates
    Returns list of parsed candidates with pagination.
    """
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    pagination = Candidate.query.order_by(Candidate.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    candidates = []
    
    for c in pagination.items:
        edu_parsed = {}
        if c.education:
            try:
                edu_parsed = json.loads(c.education)
            except Exception:
                edu_parsed = {"degree": c.education}
                
        candidates.append({
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "phone": c.phone,
            "address": c.address,
            "linkedin": c.linkedin,
            "github": c.github,
            "experience_years": c.experience_years,
            "education": edu_parsed,
            "skills": [s.skill_name for s in c.skills],
            "created_at": c.created_at.isoformat()
        })
        
    return jsonify({
        "candidates": candidates,
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev
    })

@api_bp.route('/candidate/<int:candidate_id>', methods=['GET'])
def get_candidate(candidate_id):
    """
    GET /api/candidate/<id>
    Retrieve a single candidate profile.
    """
    c = Candidate.query.get_or_404(candidate_id)
    edu_parsed = {}
    if c.education:
        try:
            edu_parsed = json.loads(c.education)
        except Exception:
            edu_parsed = {"degree": c.education}
            
    return jsonify({
        "id": c.id,
        "name": c.name,
        "email": c.email,
        "phone": c.phone,
        "address": c.address,
        "linkedin": c.linkedin,
        "github": c.github,
        "experience_years": c.experience_years,
        "education": edu_parsed,
        "skills": [s.skill_name for s in c.skills],
        "created_at": c.created_at.isoformat()
    })

@api_bp.route('/candidate/<int:candidate_id>', methods=['PUT'])
def update_candidate(candidate_id):
    """
    PUT /api/candidate/<id>
    Updates a candidate profile.
    """
    c = Candidate.query.get_or_404(candidate_id)
    data = request.get_json() or {}
    
    # Validation
    if 'name' in data and not data['name'].strip():
        return jsonify({"error": "Name cannot be empty"}), 400
        
    # Update candidate fields
    if 'name' in data:
        c.name = data['name']
    if 'email' in data:
        c.email = data['email']
    if 'phone' in data:
        c.phone = data['phone']
    if 'address' in data:
        c.address = data['address']
    if 'linkedin' in data:
        c.linkedin = data['linkedin']
    if 'github' in data:
        c.github = data['github']
    if 'experience_years' in data:
        try:
            c.experience_years = float(data['experience_years'])
        except ValueError:
            return jsonify({"error": "Experience must be a decimal number"}), 400
            
    if 'education' in data:
        # If education is passed as a dict, convert to JSON
        if isinstance(data['education'], dict):
            c.education = json.dumps(data['education'])
        else:
            c.education = data['education']
            
    if 'skills' in data:
        # Re-associate skills
        c.skills = []
        for s_name in data['skills']:
            s_name = s_name.strip()
            if not s_name:
                continue
            skill = Skill.query.filter_by(skill_name=s_name).first()
            if not skill:
                skill = Skill(skill_name=s_name)
                db.session.add(skill)
                db.session.flush()
            if skill not in c.skills:
                c.skills.append(skill)
                
    db.session.commit()
    
    return jsonify({
        "message": "Candidate updated successfully",
        "candidate": {
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "skills": [s.skill_name for s in c.skills]
        }
    })

@api_bp.route('/candidate/<int:candidate_id>', methods=['DELETE'])
def delete_candidate(candidate_id):
    """
    DELETE /api/candidate/<id>
    Deletes a candidate and cascade deletes linked resumes.
    """
    c = Candidate.query.get_or_404(candidate_id)
    db.session.delete(c)
    db.session.commit()
    return jsonify({"message": f"Candidate {candidate_id} deleted successfully"})

@api_bp.route('/search', methods=['GET'])
def search():
    """
    GET /api/search
    Advanced search candidates endpoint.
    """
    name_query = request.args.get('name', '').strip()
    skill_query = request.args.get('skill', '').strip()
    degree_query = request.args.get('degree', '').strip()
    exp_query = request.args.get('experience', '').strip()
    
    query = Candidate.query
    
    if name_query:
        query = query.filter(Candidate.name.ilike(f'%{name_query}%'))
    if skill_query:
        query = query.filter(Candidate.skills.any(Skill.skill_name.ilike(f'%{skill_query}%')))
    if degree_query:
        query = query.filter(Candidate.education.ilike(f'%{degree_query}%'))
    if exp_query:
        try:
            exp_val = float(exp_query)
            query = query.filter(Candidate.experience_years >= exp_val)
        except ValueError:
            pass
            
    candidates = []
    for c in query.all():
        edu_parsed = {}
        if c.education:
            try:
                edu_parsed = json.loads(c.education)
            except Exception:
                edu_parsed = {"degree": c.education}
        candidates.append({
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "phone": c.phone,
            "experience_years": c.experience_years,
            "education": edu_parsed,
            "skills": [s.skill_name for s in c.skills]
        })
        
    return jsonify({"candidates": candidates})
