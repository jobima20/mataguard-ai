import pytest
import json
from unittest.mock import patch, MagicMock
import sys
import os

# Add app directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.app import app

@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.test_client() as client:
        with app.app_context():
            yield client

@pytest.fixture
def valid_assessment_data():
    """Valid assessment data for testing"""
    return {
        'Age': 28,
        'SystolicBP': 120,
        'DiastolicBP': 80,
        'BS': 8.5,
        'BodyTemp': 98.6,
        'HeartRate': 75,
        'State': 'Karnataka'
    }

@pytest.fixture
def invalid_assessment_data():
    """Invalid assessment data for testing"""
    return {
        'Age': 60,  # Too old
        'SystolicBP': 250,  # Too high
        'DiastolicBP': 30,  # Too low
        'BS': -5,  # Invalid
        'BodyTemp': 120,  # Too high
        'HeartRate': 200  # Too high
    }

class TestHealthEndpoints:
    """Test health and basic endpoints"""
    
    def test_home_page(self, client):
        """Test home page loads"""
        response = client.get('/')
        assert response.status_code == 200
        assert b'MataGuard' in response.data
    
    def test_health_check(self, client):
        """Test API health endpoint"""
        response = client.get('/api/health')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['status'] == 'healthy'
        assert 'timestamp' in data

class TestAssessmentEndpoints:
    """Test assessment-related endpoints"""
    
    @patch('app.app.predict_risk')
    @patch('app.app.validate_input')
    def test_predict_success(self, mock_validate, mock_predict, client, valid_assessment_data):
        """Test successful prediction"""
        # Mock validation
        mock_validate.return_value = None  # No validation error
        
        # Mock prediction result
        mock_result = {
            'risk_level': 'low',
            'confidence': 0.85,
            'shap_explanation': [
                {'feature': 'Age', 'value': 28, 'shap_value': -0.1},
                {'feature': 'SystolicBP', 'value': 120, 'shap_value': 0.05}
            ]
        }
        mock_predict.return_value = mock_result
        
        response = client.post('/api/predict', 
                             data=json.dumps(valid_assessment_data),
                             content_type='application/json')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['risk_level'] == 'low'
        assert data['confidence'] == 0.85
        assert 'timestamp' in data
    
    @patch('app.app.validate_input')
    def test_predict_validation_error(self, mock_validate, client, invalid_assessment_data):
        """Test prediction with validation error"""
        mock_validate.return_value = "Age must be between 15 and 50"
        
        response = client.post('/api/predict',
                             data=json.dumps(invalid_assessment_data),
                             content_type='application/json')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_predict_no_data(self, client):
        """Test prediction without data"""
        response = client.post('/api/predict')
        assert response.status_code == 400
        
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.app.predict_risk')
    @patch('app.app.validate_input')
    def test_predict_server_error(self, mock_validate, mock_predict, client, valid_assessment_data):
        """Test prediction with server error"""
        mock_validate.return_value = None
        mock_predict.side_effect = Exception("Model error")
        
        response = client.post('/api/predict',
                             data=json.dumps(valid_assessment_data),
                             content_type='application/json')
        
        assert response.status_code == 500
        data = json.loads(response.data)
        assert 'error' in data

class TestSessionManagement:
    """Test session and history management"""
    
    @patch('app.app.predict_risk')
    @patch('app.app.validate_input')
    def test_history_storage(self, mock_validate, mock_predict, client, valid_assessment_data):
        """Test that predictions are stored in history"""
        mock_validate.return_value = None
        mock_result = {
            'risk_level': 'medium',
            'confidence': 0.78,
            'shap_explanation': []
        }
        mock_predict.return_value = mock_result
        
        # Make prediction
        response = client.post('/api/predict',
                             data=json.dumps(valid_assessment_data),
                             content_type='application/json')
        assert response.status_code == 200
        
        # Check history
        response = client.get('/api/history')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['count'] == 1
        assert len(data['history']) == 1
        assert data['history'][0]['risk_level'] == 'medium'
    
    def test_guest_login(self, client):
        """Test guest login functionality"""
        response = client.post('/api/guest-login')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['status'] == 'success'

class TestPageRoutes:
    """Test page rendering"""
    
    def test_assessment_page(self, client):
        """Test assessment page loads"""
        response = client.get('/assessment')
        assert response.status_code == 200
        assert b'Health Assessment' in response.data
    
    def test_resources_page(self, client):
        """Test resources page loads"""
        response = client.get('/resources')
        assert response.status_code == 200
    
    def test_profile_page(self, client):
        """Test profile page loads"""
        response = client.get('/profile')
        assert response.status_code == 200

class TestErrorHandling:
    """Test error handling"""
    
    def test_404_error(self, client):
        """Test 404 error handling"""
        response = client.get('/nonexistent-page')
        assert response.status_code == 404
    
    def test_invalid_json(self, client):
        """Test invalid JSON handling"""
        response = client.post('/api/predict',
                             data='invalid json',
                             content_type='application/json')
        assert response.status_code == 400

# Integration Tests
class TestIntegration:
    """Integration tests for complete workflows"""
    
    @patch('app.app.predict_risk')
    @patch('app.app.validate_input')
    def test_complete_assessment_workflow(self, mock_validate, mock_predict, client, valid_assessment_data):
        """Test complete assessment workflow"""
        mock_validate.return_value = None
        mock_result = {
            'risk_level': 'high',
            'confidence': 0.92,
            'shap_explanation': [
                {'feature': 'SystolicBP', 'value': 120, 'shap_value': 0.3},
                {'feature': 'Age', 'value': 28, 'shap_value': -0.1}
            ]
        }
        mock_predict.return_value = mock_result
        
        # 1. Load assessment page
        response = client.get('/assessment')
        assert response.status_code == 200
        
        # 2. Submit assessment
        response = client.post('/api/predict',
                             data=json.dumps(valid_assessment_data),
                             content_type='application/json')
        assert response.status_code == 200
        
        # 3. Check results stored
        response = client.get('/api/history')
        data = json.loads(response.data)
        assert data['count'] == 1
        
        # 4. Load results page
        response = client.get('/results')
        assert response.status_code == 200

# Performance Tests
class TestPerformance:
    """Test performance aspects"""
    
    @patch('app.app.predict_risk')
    @patch('app.app.validate_input')
    def test_concurrent_predictions(self, mock_validate, mock_predict, client, valid_assessment_data):
        """Test handling multiple concurrent predictions"""
        import threading
        import time
        
        mock_validate.return_value = None
        mock_predict.return_value = {
            'risk_level': 'low',
            'confidence': 0.8,
            'shap_explanation': []
        }
        
        results = []
        
        def make_request():
            response = client.post('/api/predict',
                                 data=json.dumps(valid_assessment_data),
                                 content_type='application/json')
            results.append(response.status_code)
        
        # Create multiple threads
        threads = []
        for _ in range(5):
            t = threading.Thread(target=make_request)
            threads.append(t)
            t.start()
        
        # Wait for all threads
        for t in threads:
            t.join()
        
        # All should succeed
        assert all(code == 200 for code in results)
        assert len(results) == 5

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
