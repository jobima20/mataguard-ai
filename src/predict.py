import joblib
import numpy as np
import pandas as pd
import os
from typing import Dict, Any, List, Tuple
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load models once at module import
MODEL_DIR = os.path.join(os.path.dirname(__file__), '..', 'models')
ENSEMBLE_MODEL_PATH = os.path.join(MODEL_DIR, 'final_ensemble_model.pkl')
LABEL_ENCODER_PATH = os.path.join(MODEL_DIR, 'label_encoder.pkl')

# Global model variables
ensemble_model = None
label_encoder = None

def load_models():
    """Load ML models on startup"""
    global ensemble_model, label_encoder
    
    try:
        if os.path.exists(ENSEMBLE_MODEL_PATH):
            ensemble_model = joblib.load(ENSEMBLE_MODEL_PATH)
            logger.info("✅ Ensemble model loaded successfully")
        else:
            logger.warning("⚠️ Ensemble model file not found")
            
        if os.path.exists(LABEL_ENCODER_PATH):
            label_encoder = joblib.load(LABEL_ENCODER_PATH)
            logger.info("✅ Label encoder loaded successfully")
        else:
            logger.warning("⚠️ Label encoder file not found")
            
    except Exception as e:
        logger.error(f"❌ Error loading models: {e}")
        ensemble_model = None
        label_encoder = None

def validate_input(data: Dict[str, Any]) -> str:
    """Validate input data for prediction"""
    required_fields = ['Age', 'SystolicBP', 'DiastolicBP', 'BS', 'HeartRate', 'BodyTemp']
    
    # Check required fields
    for field in required_fields:
        if field not in data:
            return f"Missing required field: {field}"
        
        try:
            value = float(data[field])
        except (ValueError, TypeError):
            return f"Invalid value for {field}: must be a number"
    
    # Validate ranges
    age = float(data['Age'])
    if not (15 <= age <= 50):
        return "Age must be between 15 and 50 years"
    
    systolic = float(data['SystolicBP'])
    if not (80 <= systolic <= 200):
        return "Systolic BP must be between 80 and 200 mmHg"
    
    diastolic = float(data['DiastolicBP'])
    if not (50 <= diastolic <= 120):
        return "Diastolic BP must be between 50 and 120 mmHg"
    
    bs = float(data['BS'])
    if not (3.0 <= bs <= 25.0):
        return "Blood Sugar must be between 3.0 and 25.0 mmol/L"
    
    heart_rate = float(data['HeartRate'])
    if not (50 <= heart_rate <= 150):
        return "Heart Rate must be between 50 and 150 BPM"
    
    body_temp = float(data['BodyTemp'])
    if not (95.0 <= body_temp <= 105.0):
        return "Body Temperature must be between 95.0 and 105.0 °F"
    
    return None  # No validation errors

def engineer_features(data: Dict[str, Any]) -> List[float]:
    """Create engineered features matching your Phase 2 model"""
    age = float(data['Age'])
    systolic_bp = float(data['SystolicBP'])
    diastolic_bp = float(data['DiastolicBP'])
    bs = float(data['BS'])
    body_temp = float(data['BodyTemp'])
    heart_rate = float(data['HeartRate'])
    
    # Risk indicators (based on your feature importance)
    bp_risk = 1 if (systolic_bp > 140 or diastolic_bp > 90) else 0
    age_risk = 1 if (age < 18 or age > 35) else 0
    bs_risk = 1 if bs > 10 else 0
    temp_risk = 1 if abs(body_temp - 98.6) > 2 else 0
    hr_risk = 1 if (heart_rate < 60 or heart_rate > 100) else 0
    
    # Clinical risk score
    clinical_risk = np.mean([bp_risk, age_risk, bs_risk, temp_risk, hr_risk])
    
    # Regional MMR risk (simplified - you can enhance this)
    state = data.get('State', 'Unknown')
    high_mmr_states = ['Assam', 'Bihar', 'Madhya Pradesh', 'Rajasthan', 'Uttar Pradesh']
    national_mmr_risk = 0.15 if state in high_mmr_states else 0.10
    
    # Socio risk score (simplified)
    socio_risk = 0.5  # Default value - you can enhance this
    
    # Feature vector matching your model
    features = [
        age, systolic_bp, diastolic_bp, bs, body_temp, heart_rate,
        bp_risk, age_risk, bs_risk, temp_risk, hr_risk, 
        clinical_risk, national_mmr_risk, socio_risk
    ]
    
    return features

def predict_risk(data: Dict[str, Any]) -> Dict[str, Any]:
    """Make risk prediction using the trained model"""
    
    # Load models if not already loaded
    if ensemble_model is None or label_encoder is None:
        load_models()
    
    if ensemble_model is None:
        # Fallback prediction if model not available
        return create_fallback_prediction(data)
    
    try:
        # Validate input
        validation_error = validate_input(data)
        if validation_error:
            raise ValueError(validation_error)
        
        # Engineer features
        features = engineer_features(data)
        X = np.array(features).reshape(1, -1)
        
        # Make prediction
        prediction = ensemble_model.predict(X)[0]
        prediction_proba = ensemble_model.predict_proba(X)[0]
        
        # Get risk level
        if label_encoder:
            risk_level = label_encoder.inverse_transform([prediction])[0]
        else:
            risk_levels = ['low', 'medium', 'high']
            risk_level = risk_levels[prediction] if prediction < len(risk_levels) else 'unknown'
        
        # Get confidence
        confidence = float(prediction_proba[prediction])
        
        # Create SHAP-like explanation
        feature_names = [
            'Age', 'SystolicBP', 'DiastolicBP', 'BS', 'BodyTemp', 'HeartRate',
            'BP_Risk', 'Age_Risk', 'BS_Risk', 'Temp_Risk', 'HR_Risk',
            'Clinical_Risk_Score', 'National_MMR_Risk', 'SocioRisk'
        ]
        
        # Feature importance (based on your analysis)
        feature_importance = [
            0.106, 0.180, 0.081, 0.318, 0.057, 0.064,
            0.046, 0.035, 0.028, 0.025, 0.022,
            0.020, 0.013, 0.066
        ]
        
        # Create explanation
        explanation = []
        for i, (name, importance, value) in enumerate(zip(feature_names, feature_importance, features)):
            if importance > 0.05:  # Only show important features
                shap_value = importance * (1 if prediction > 0 else -1)
                explanation.append({
                    'feature': name,
                    'value': value,
                    'shap_value': float(shap_value),
                    'importance': float(importance)
                })
        
        # Sort by importance
        explanation.sort(key=lambda x: abs(x['shap_value']), reverse=True)
        
        result = {
            'success': True,
            'risk_level': risk_level,
            'confidence': confidence,
            'prediction_probabilities': {
                'low': float(prediction_proba[0]) if len(prediction_proba) > 0 else 0.0,
                'medium': float(prediction_proba[1]) if len(prediction_proba) > 1 else 0.0,
                'high': float(prediction_proba[2]) if len(prediction_proba) > 2 else 0.0
            },
            'shap_explanation': explanation[:5],  # Top 5 factors
            'input_data': data,
            'model_version': '2.0.0'
        }
        
        return result
        
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        return {
            'success': False,
            'error': str(e),
            'fallback': create_fallback_prediction(data)
        }

def create_fallback_prediction(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create simple rule-based prediction when ML model unavailable"""
    try:
        age = float(data.get('Age', 25))
        systolic = float(data.get('SystolicBP', 120))
        diastolic = float(data.get('DiastolicBP', 80))
        bs = float(data.get('BS', 8))
        temp = float(data.get('BodyTemp', 98.6))
        hr = float(data.get('HeartRate', 75))
        
        risk_score = 0
        factors = []
        
        # Simple risk calculation
        if age < 18 or age > 35:
            risk_score += 2
            factors.append("Age outside optimal range")
        
        if systolic > 140 or diastolic > 90:
            risk_score += 3
            factors.append("High blood pressure")
        
        if bs > 11:
            risk_score += 3
            factors.append("Elevated blood sugar")
        
        if abs(temp - 98.6) > 2:
            risk_score += 1
            factors.append("Abnormal temperature")
        
        if hr < 60 or hr > 100:
            risk_score += 1
            factors.append("Abnormal heart rate")
        
        # Determine risk level
        if risk_score >= 6:
            risk_level = 'high'
            confidence = 0.75
        elif risk_score >= 3:
            risk_level = 'medium'
            confidence = 0.70
        else:
            risk_level = 'low'
            confidence = 0.65
        
        return {
            'success': True,
            'risk_level': risk_level,
            'confidence': confidence,
            'shap_explanation': [
                {'feature': factor, 'value': 'Detected', 'shap_value': 0.1 * (i + 1)}
                for i, factor in enumerate(factors[:3])
            ],
            'fallback_mode': True,
            'message': 'Using simplified risk calculation'
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': f'Fallback prediction failed: {str(e)}',
            'risk_level': 'unknown',
            'confidence': 0.0
        }

# Load models on import
load_models()
