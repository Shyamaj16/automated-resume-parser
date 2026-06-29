from datetime import datetime
from app.database import db

class Resume(db.Model):
    __tablename__ = 'resumes'

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('candidates.id', ondelete='CASCADE'), nullable=True)
    original_filename = db.Column(db.String(255), nullable=False)
    parsed_text = db.Column(db.Text, nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    candidate = db.relationship('Candidate', back_populates='resumes')

    def __repr__(self):
        return f'<Resume {self.original_filename}>'
