import unittest
from app import create_app, db, mail
from app.models import Override

class AppTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only', 'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:', 'WTF_CSRF_ENABLED': False, 'MAIL_SUPPRESS_SEND': True})
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
    def login(self, name='student'):
        self.client.post('/register', data={'username': name, 'password': 'password123'})
        self.client.post('/login', data={'username': name, 'password': 'password123'})
    def submit(self):
        return self.client.post('/override', data={'student_name':'Demo Student','student_id':'V12345678','course_name':'Software Engineering','course_number':'CMSC 426'}, follow_redirects=True)
    def test_home(self):
        self.assertEqual(self.client.get('/').status_code, 200)
    def test_auth_required(self):
        self.assertEqual(self.client.get('/override').status_code, 302)
    def test_validation(self):
        self.login()
        self.assertEqual(self.client.post('/override', data={}).status_code, 400)
    def test_submit_and_email(self):
        self.login()
        with self.app.app_context(), mail.record_messages() as outbox:
            response = self.submit()
            self.assertIn(b'The course override has been submitted.', response.data)
            self.assertEqual(Override.query.count(), 1)
            self.assertEqual(len(outbox), 1)
    def test_authorization(self):
        self.login()
        self.submit()
    
        self.client.post('/logout')
        self.login('other')
    
        # Another user cannot access the original request
        self.assertEqual(self.client.get('/request/1').status_code, 403)
    
        # Another user should have an empty request history
        response = self.client.get('/history')
    
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'No requests yet.', response.data)
        self.assertNotIn(b'Demo Student', response.data)
    def test_404(self):
        self.assertEqual(self.client.get('/missing').status_code, 404)
    def test_500(self):
        from flask import abort
        self.app.add_url_rule('/test-error', view_func=lambda: abort(500))
        self.assertIn(b'Something went wrong.', self.client.get('/test-error').data)

if __name__ == '__main__':
    unittest.main()
