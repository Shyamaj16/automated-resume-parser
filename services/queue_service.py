import os
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from app.database import db
from models.candidate import Candidate
from models.skill import Skill
from models.resume import Resume
from parser.nlp_parser import parse_resume_content
from app import celery_app

logger = logging.getLogger(__name__)

# ThreadPoolExecutor for local fallback background processing
local_executor = ThreadPoolExecutor(max_workers=4)

def db_store_parsed_resume(resume_id, parsed_data):
    """
    Stores parsed resume data in the database.
    Updates or creates a candidate and links them to the resume.
    """
    try:
        # Load resume from DB
        resume = Resume.query.get(resume_id)
        if not resume:
            logger.error(f"Resume with ID {resume_id} not found.")
            return False

        # Create new candidate
        candidate = Candidate(
            name=parsed_data['name'],
            email=parsed_data['email'],
            phone=parsed_data['phone'],
            address=parsed_data['address'],
            linkedin=parsed_data['linkedin'],
            github=parsed_data['github'],
            experience_years=parsed_data['experience_years'],
            education=json.dumps(parsed_data['education'])
        )
        db.session.add(candidate)
        db.session.flush() # Get candidate ID before committing

        # Associate skills
        for skill_name in parsed_data['skills']:
            # Find or create skill
            skill = Skill.query.filter_by(skill_name=skill_name).first()
            if not skill:
                skill = Skill(skill_name=skill_name)
                db.session.add(skill)
                db.session.flush()
            if skill not in candidate.skills:
                candidate.skills.append(skill)

        # Link candidate to resume and update parsed text
        resume.candidate_id = candidate.id
        resume.parsed_text = parsed_data['parsed_text']
        db.session.commit()
        logger.info(f"Successfully processed and stored resume {resume_id} for candidate {candidate.name}")
        return True
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error saving parsed resume {resume_id} to DB: {e}")
        return False

def parse_resume_sync(resume_id, filepath):
    """Synchronous parsing handler for thread pool or direct worker invocation"""
    try:
        logger.info(f"Starting synchronous parse for resume {resume_id} at {filepath}")
        parsed_data = parse_resume_content(filepath)
        db_store_parsed_resume(resume_id, parsed_data)
        # We can keep the uploaded file or delete it. Since we save the text, 
        # let's keep it to allow raw viewing if necessary, or we can keep it as is.
        # Actually, let's keep the files in the uploads folder.
    except Exception as e:
        logger.error(f"Failed parsing resume {resume_id}: {e}")

@celery_app.task(name='tasks.parse_resume_task')
def parse_resume_task(resume_id, filepath):
    """Celery background task"""
    parse_resume_sync(resume_id, filepath)

def queue_parse_resume(app, resume_id, filepath):
    """
    Submits a background task to parse the resume.
    If Celery is active (i.e. USE_CELERY is True in config), sends to Celery.
    Otherwise, runs in a local thread pool using app context.
    """
    if app.config.get('USE_CELERY'):
        try:
            parse_resume_task.delay(resume_id, filepath)
            logger.info(f"Queued resume {resume_id} via Celery task")
            return True
        except Exception as e:
            logger.warning(f"Failed to queue via Celery: {e}. Falling back to thread pool.")
            
    # Fallback to local background thread
    def run_in_context():
        with app.app_context():
            parse_resume_sync(resume_id, filepath)

    local_executor.submit(run_in_context)
    logger.info(f"Queued resume {resume_id} via local background thread")
    return True
