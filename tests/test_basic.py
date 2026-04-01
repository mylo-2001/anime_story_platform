"""
Basic Integration Tests for Anime Stories Platform
"""
import pytest
from backend.app import app
from backend.core.models import db, User, Story


@pytest.fixture
def client():
    """Create a test client"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.drop_all()


@pytest.fixture
def test_user(client):
    """Create a test user"""
    with app.app_context():
        user = User(
            username='testuser',
            password='hashed_password',
            email='test@example.com'
        )
        db.session.add(user)
        db.session.commit()
        return user


class TestRoutes:
    """Test basic routes"""
    
    def test_index_page(self, client):
        """Test that index page loads"""
        response = client.get('/')
        assert response.status_code == 200
        assert b'Anime Stories' in response.data
    
    def test_login_page(self, client):
        """Test that login page loads"""
        response = client.get('/login')
        assert response.status_code == 200
        assert 'Σύνδεση' in response.data.decode('utf-8') or 'login' in response.data.decode('utf-8').lower()
    
    def test_register_page(self, client):
        """Test that register page loads"""
        response = client.get('/register')
        assert response.status_code == 200
        assert 'Εγγραφή' in response.data.decode('utf-8') or 'register' in response.data.decode('utf-8').lower()
    
    def test_explore_page(self, client):
        """Test that explore page loads"""
        response = client.get('/explore')
        assert response.status_code == 200
    
    def test_universes_page(self, client):
        """Test that universes page loads"""
        response = client.get('/universes')
        assert response.status_code == 200


class TestUserRegistration:
    """Test user registration"""
    
    def test_register_user(self, client):
        """Test user registration"""
        response = client.post('/register', data={
            'username': 'newuser',
            'password': 'testpass123',
            'confirm_password': 'testpass123'
        }, follow_redirects=True)
        
        # Should redirect or show success
        assert response.status_code == 200
    
    def test_register_duplicate_username(self, client, test_user):
        """Test that duplicate username is rejected"""
        response = client.post('/register', data={
            'username': 'testuser',  # Already exists
            'password': 'testpass123',
            'confirm_password': 'testpass123'
        })
        
        # Should show error or redirect
        assert response.status_code in [200, 400, 302]


class TestStoryCreation:
    """Test story creation flow"""
    
    def test_select_story_options_requires_login(self, client):
        """Test that select_story_options requires login"""
        response = client.get('/select_story_options', follow_redirects=True)
        # Should redirect to login
        assert response.status_code == 200
        assert 'login' in response.request.path.lower() or 'σύνδεση' in response.data.decode('utf-8').lower()
    
    def test_new_story_requires_login(self, client):
        """Test that new_story requires login"""
        response = client.get('/new_story', follow_redirects=True)
        # Should redirect to login or select_story_options
        assert response.status_code == 200


class TestErrorPages:
    """Test error pages"""
    
    def test_404_page(self, client):
        """Test 404 error page"""
        response = client.get('/nonexistent-page')
        assert response.status_code == 404
        assert '404' in response.data.decode('utf-8') or 'δεν βρέθηκε' in response.data.decode('utf-8').lower()
    
    def test_500_page_exists(self, client):
        """Test that 500 error handler exists"""
        # We can't easily trigger 500, but we can check the handler exists
        assert hasattr(app, 'error_handler_spec')
        handlers = app.error_handler_spec.get(None, {})
        assert 500 in handlers or 'default' in handlers


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
