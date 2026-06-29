import unittest
import json
from io import BytesIO
from app import create_app
from app.database import db
from models import Candidate, Skill, Resume

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['WTF_CSRF_ENABLED'] = False
        
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_get_candidates_empty(self):
        response = self.client.get('/api/candidates')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertEqual(len(data['candidates']), 0)
        self.assertEqual(data['total'], 0)

    def test_crud_candidate(self):
        # Create
        c = Candidate(name="David Miller", email="david@email.com", experience_years=2.0)
        db.session.add(c)
        db.session.commit()
        
        # Read
        response = self.client.get(f'/api/candidate/{c.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertEqual(data['name'], "David Miller")
        
        # Update (PUT)
        update_payload = {
            "name": "David Miller Jr.",
            "email": "david.new@email.com",
            "experience_years": 3.0,
            "skills": ["Python", "Flask", "Docker"]
        }
        response = self.client.put(
            f'/api/candidate/{c.id}',
            data=json.dumps(update_payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        
        # Verify update
        response = self.client.get(f'/api/candidate/{c.id}')
        data = json.loads(response.data.decode())
        self.assertEqual(data['name'], "David Miller Jr.")
        self.assertEqual(data['email'], "david.new@email.com")
        self.assertEqual(data['experience_years'], 3.0)
        self.assertIn("Python", data['skills'])
        
        # Delete
        response = self.client.delete(f'/api/candidate/{c.id}')
        self.assertEqual(response.status_code, 200)
        
        # Verify deletion
        response = self.client.get(f'/api/candidate/{c.id}')
        self.assertEqual(response.status_code, 404)

    def test_search_endpoint(self):
        c1 = Candidate(name="John Doe", experience_years=5.0)
        c2 = Candidate(name="Jane Smith", experience_years=1.0)
        
        s1 = Skill(skill_name="Python")
        s2 = Skill(skill_name="Java")
        
        db.session.add_all([c1, c2, s1, s2])
        db.session.commit()
        
        c1.skills.append(s1)
        c2.skills.append(s2)
        db.session.commit()
        
        # Search by name
        response = self.client.get('/api/search?name=Jane')
        data = json.loads(response.data.decode())
        self.assertEqual(len(data['candidates']), 1)
        self.assertEqual(data['candidates'][0]['name'], "Jane Smith")
        
        # Search by skill
        response = self.client.get('/api/search?skill=Python')
        data = json.loads(response.data.decode())
        self.assertEqual(len(data['candidates']), 1)
        self.assertEqual(data['candidates'][0]['name'], "John Doe")
        
        # Search by experience
        response = self.client.get('/api/search?experience=3')
        data = json.loads(response.data.decode())
        self.assertEqual(len(data['candidates']), 1)
        self.assertEqual(data['candidates'][0]['name'], "John Doe")

    def test_upload_endpoint_validation(self):
        # Missing file in request
        response = self.client.post('/api/upload')
        self.assertEqual(response.status_code, 400)
        
        # Empty filename
        data = {'file': (BytesIO(b"dummy text"), '')}
        response = self.client.post('/api/upload', data=data, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 202) # Accept but skip empty

if __name__ == '__main__':
    unittest.main()
