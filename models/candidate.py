from datetime import datetime
from app.database import db
from models.skill import candidate_skills

class Candidate(db.Model):
    __tablename__ = 'candidates'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(120), index=True, nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    address = db.Column(db.Text, nullable=True)
    linkedin = db.Column(db.String(255), nullable=True)
    github = db.Column(db.String(255), nullable=True)
    experience_years = db.Column(db.Float, default=0.0, nullable=True)
    education = db.Column(db.Text, nullable=True)  # Store structured/JSON parsed details
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    skills = db.relationship('Skill', secondary=candidate_skills, backref=db.backref('candidates', lazy='dynamic'))
    resumes = db.relationship('Resume', back_populates='candidate', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Candidate {self.name}>'
