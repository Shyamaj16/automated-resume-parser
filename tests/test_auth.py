import unittest
from app import create_app
from app.database import db
from models.user import User

class TestAuth(unittest.TestCase):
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

    def test_registration(self):
        response = self.client.post('/auth/register', data={
            'username': 'testuser',
            'email': 'test@email.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        
        self.assertIn(b'Account created successfully', response.data)
        user = User.query.filter_by(username='testuser').first()
        self.assertIsNotNone(user)
        self.assertEqual(user.email, 'test@email.com')
        self.assertTrue(user.check_password('password123'))

    def test_login_logout(self):
        # Register a mock user
        user = User(username='testuser', email='test@email.com')
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
            
        # Log in
        response = self.client.post('/auth/login', data={
            'email_or_username': 'testuser',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertIn(b'Logged in successfully', response.data)
        
        # Log out
        response = self.client.get('/auth/logout', follow_redirects=True)
        self.assertIn(b'You have been logged out', response.data)

    def test_dashboard_protection(self):
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/auth/login', response.headers['Location'])

if __name__ == '__main__':
    unittest.main()
