import unittest
from app import create_app
from app.database import db
from models import Candidate, Skill, Resume

class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_candidate_creation(self):
        c = Candidate(name="Alice Smith", email="alice@email.com", experience_years=3.5)
        db.session.add(c)
        db.session.commit()
        
        self.assertIsNotNone(c.id)
        fetched = Candidate.query.get(c.id)
        self.assertEqual(fetched.name, "Alice Smith")
        self.assertEqual(fetched.email, "alice@email.com")
        self.assertEqual(fetched.experience_years, 3.5)

    def test_skills_relationship(self):
        c = Candidate(name="Bob", email="bob@email.com")
        s1 = Skill(skill_name="Python")
        s2 = Skill(skill_name="React")
        db.session.add_all([c, s1, s2])
        db.session.commit()
        
        c.skills.append(s1)
        c.skills.append(s2)
        db.session.commit()
        
        fetched = Candidate.query.get(c.id)
        self.assertEqual(len(fetched.skills), 2)
        self.assertIn(s1, fetched.skills)
        self.assertIn(s2, fetched.skills)

    def test_resume_cascade_delete(self):
        c = Candidate(name="Charlie", email="charlie@email.com")
        db.session.add(c)
        db.session.flush()
        
        r = Resume(candidate_id=c.id, original_filename="charlie_cv.pdf", parsed_text="parsed data")
        db.session.add(r)
        db.session.commit()
        
        # Verify both exist
        self.assertIsNotNone(Candidate.query.get(c.id))
        self.assertIsNotNone(Resume.query.get(r.id))
        
        # Delete candidate
        db.session.delete(c)
        db.session.commit()
        
        # Resume should be deleted as well (cascade)
        self.assertIsNone(Candidate.query.get(c.id))
        self.assertIsNone(Resume.query.get(r.id))

if __name__ == '__main__':
    unittest.main()
