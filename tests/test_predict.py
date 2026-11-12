import pytest
import sys
import os
import numpy as np
import json

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

try:
    from predict import predict_risk, validate_input, engineer_features, create_fallback_prediction
except ImportError:
    pytest.skip("ML modules not available", allow_module_level=True)

class TestPredictModule:
    """Test ML prediction functionality"""
    
    def test_validate_input_valid_data(self):
        """Test input validation with valid data"""
        valid_data = {
            'Age': 25,
            'SystolicBP': 120,
            'DiastolicBP': 80,
            'BS': 8.5,
            'HeartRate': 75,
            'BodyTemp': 98.6
        }
        result = validate_input(valid_data)
        assert result is None  # No validation errors
    
    def test_validate_input_missing_fields(self):
        """Test input validation with missing fields"""
        invalid_data = {'Age': 25}  # Missing required fields
        result = validate_input(invalid_data)
        assert "Missing required field" in result
    
    def test_validate_input_invalid_ranges(self):
        """Test input validation with invalid ranges"""
        invalid_data = {
            'Age': 60,  # Too old
            'SystolicBP': 120,
            'DiastolicBP': 80,
            'BS': 8.5,
            'HeartRate': 75,
            'BodyTemp': 98.6
        }
        result = validate_input(invalid_data)
        assert "Age must be between 15 and 50" in result
    
    def test_engineer_features(self):
        """Test feature engineering"""
        test_data = {
            'Age': 28,
            'SystolicBP': 145,
            'DiastolicBP': 95,
            'BS': 11.5,
            'HeartRate': 88,
            'BodyTemp': 99.2,
            'State': 'Bihar'
        }
        features = engineer_features(test_data)
        
        # Should return 14 features
        assert len(features) == 14
        assert features[0] == 28  # Age
        assert features[1] == 145  # SystolicBP
        assert features[6] == 1  # BP_Risk (BP > 140/90)
        assert features[8] == 1  # BS_Risk (BS > 10)
    
    def test_predict_risk_success(self):
        """Test successful risk prediction"""
        test_data = {
            'Age': 25,
            'SystolicBP': 110,
            'DiastolicBP': 70,
            'BS': 7.5,
            'HeartRate': 70,
            'BodyTemp': 98.6,
            'State': 'Kerala'
        }
        result = predict_risk(test_data)
        
        assert 'success' in result
        assert 'risk_level' in result
        assert 'confidence' in result
        assert 'prediction_probabilities' in result
        
        # Check risk level is valid
        valid_risks = ['low risk', 'mid risk', 'high risk']
        assert result['risk_level'] in valid_risks
    
    def test_predict_risk_high_risk(self):
        """Test high risk prediction"""
        high_risk_data = {
            'Age': 35,
            'SystolicBP': 160,
            'DiastolicBP': 100,
            'BS': 15.0,
            'HeartRate': 95,
            'BodyTemp': 100.5,
            'State': 'Bihar'
        }
        result = predict_risk(high_risk_data)
        
        assert result['success'] == True
        # High confidence in some risk category
        assert result['confidence'] > 0.5
    
    def test_create_fallback_prediction(self):
        """Test fallback prediction logic"""
        test_data = {
            'Age': 28,
            'SystolicBP': 145,
            'DiastolicBP': 95,
            'BS': 11.5,
            'HeartRate': 88,
            'BodyTemp': 99.2
        }
        result = create_fallback_prediction(test_data)
        
        assert result['success'] == True
        assert result['fallback_mode'] == True
        assert 'risk_level' in result
        assert 'confidence' in result
