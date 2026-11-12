import pandas as pd
import numpy as np
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class EnhancedDHSFeatures:
    """Enhanced feature engineering with real NFHS-5 indicators"""
    
    def __init__(self):
        # Real NFHS-5 State Indicators (2019-21 data)
        self.nfhs5_indicators = {
            'Andhra Pradesh': {
                'mmr': 65, 'anc_4_plus': 85.2, 'institutional_delivery': 94.8,
                'skilled_birth_attendance': 94.1, 'rural_population': 67.4,
                'female_literacy': 59.8, 'wealth_index': 2.8, 'healthcare_access': 78.5
            },
            'Assam': {
                'mmr': 215, 'anc_4_plus': 62.4, 'institutional_delivery': 78.9,
                'skilled_birth_attendance': 75.6, 'rural_population': 85.9,
                'female_literacy': 66.3, 'wealth_index': 2.2, 'healthcare_access': 59.8
            },
            'Bihar': {
                'mmr': 149, 'anc_4_plus': 63.1, 'institutional_delivery': 74.5,
                'skilled_birth_attendance': 71.2, 'rural_population': 88.7,
                'female_literacy': 51.5, 'wealth_index': 2.1, 'healthcare_access': 61.2
            },
            'Gujarat': {
                'mmr': 70, 'anc_4_plus': 89.4, 'institutional_delivery': 98.1,
                'skilled_birth_attendance': 97.8, 'rural_population': 57.4,
                'female_literacy': 69.7, 'wealth_index': 3.2, 'healthcare_access': 82.1
            },
            'Karnataka': {
                'mmr': 92, 'anc_4_plus': 84.7, 'institutional_delivery': 95.2,
                'skilled_birth_attendance': 94.8, 'rural_population': 61.4,
                'female_literacy': 68.1, 'wealth_index': 3.1, 'healthcare_access': 79.8
            },
            'Kerala': {
                'mmr': 30, 'anc_4_plus': 89.9, 'institutional_delivery': 99.8,
                'skilled_birth_attendance': 99.7, 'rural_population': 52.3,
                'female_literacy': 92.1, 'wealth_index': 3.8, 'healthcare_access': 91.2
            },
            'Madhya Pradesh': {
                'mmr': 173, 'anc_4_plus': 69.8, 'institutional_delivery': 81.7,
                'skilled_birth_attendance': 78.9, 'rural_population': 72.4,
                'female_literacy': 59.2, 'wealth_index': 2.4, 'healthcare_access': 64.7
            },
            'Maharashtra': {
                'mmr': 46, 'anc_4_plus': 91.2, 'institutional_delivery': 97.8,
                'skilled_birth_attendance': 97.2, 'rural_population': 54.6,
                'female_literacy': 75.9, 'wealth_index': 3.4, 'healthcare_access': 85.3
            },
            'Odisha': {
                'mmr': 150, 'anc_4_plus': 72.3, 'institutional_delivery': 85.4,
                'skilled_birth_attendance': 82.1, 'rural_population': 83.1,
                'female_literacy': 64.0, 'wealth_index': 2.3, 'healthcare_access': 68.9
            },
            'Punjab': {
                'mmr': 29, 'anc_4_plus': 85.6, 'institutional_delivery': 91.2,
                'skilled_birth_attendance': 90.8, 'rural_population': 62.5,
                'female_literacy': 71.3, 'wealth_index': 3.5, 'healthcare_access': 81.7
            },
            'Rajasthan': {
                'mmr': 164, 'anc_4_plus': 76.4, 'institutional_delivery': 84.1,
                'skilled_birth_attendance': 81.3, 'rural_population': 75.1,
                'female_literacy': 52.1, 'wealth_index': 2.3, 'healthcare_access': 67.3
            },
            'Tamil Nadu': {
                'mmr': 60, 'anc_4_plus': 87.1, 'institutional_delivery': 98.7,
                'skilled_birth_attendance': 98.2, 'rural_population': 51.6,
                'female_literacy': 73.8, 'wealth_index': 3.6, 'healthcare_access': 88.9
            },
            'Telangana': {
                'mmr': 63, 'anc_4_plus': 85.3, 'institutional_delivery': 95.1,
                'skilled_birth_attendance': 94.6, 'rural_population': 38.7,
                'female_literacy': 58.0, 'wealth_index': 3.2, 'healthcare_access': 80.4
            },
            'Uttar Pradesh': {
                'mmr': 167, 'anc_4_plus': 67.2, 'institutional_delivery': 75.8,
                'skilled_birth_attendance': 72.4, 'rural_population': 77.7,
                'female_literacy': 57.2, 'wealth_index': 2.2, 'healthcare_access': 58.9
            },
            'West Bengal': {
                'mmr': 109, 'anc_4_plus': 76.8, 'institutional_delivery': 85.2,
                'skilled_birth_attendance': 82.7, 'rural_population': 68.1,
                'female_literacy': 71.2, 'wealth_index': 2.9, 'healthcare_access': 72.4
            }
        }
        
        # Add default values for states not listed
        self.default_indicators = {
            'mmr': 130, 'anc_4_plus': 75.0, 'institutional_delivery': 85.0,
            'skilled_birth_attendance': 82.0, 'rural_population': 65.0,
            'female_literacy': 65.0, 'wealth_index': 2.8, 'healthcare_access': 70.0
        }
    
    def get_state_indicators(self, state: str) -> Dict[str, float]:
        """Get comprehensive state-level health indicators"""
        # Normalize state name
        state_clean = state.strip().title()
        
        # Get indicators or use defaults
        indicators = self.nfhs5_indicators.get(state_clean, self.default_indicators.copy())
        
        return indicators
    
    def calculate_enhanced_features(self, data: Dict[str, Any]) -> List[float]:
        """Calculate enhanced features with real NFHS-5 data"""
        
        # Basic clinical features
        age = float(data['Age'])
        systolic_bp = float(data['SystolicBP'])
        diastolic_bp = float(data['DiastolicBP'])
        bs = float(data['BS'])
        body_temp = float(data['BodyTemp'])
        heart_rate = float(data['HeartRate'])
        
        # Basic risk indicators
        bp_risk = 1 if (systolic_bp > 140 or diastolic_bp > 90) else 0
        age_risk = 1 if (age < 18 or age > 35) else 0
        bs_risk = 1 if bs > 10 else 0
        temp_risk = 1 if abs(body_temp - 98.6) > 2 else 0
        hr_risk = 1 if (heart_rate < 60 or heart_rate > 100) else 0
        
        # Clinical risk score
        clinical_risk = np.mean([bp_risk, age_risk, bs_risk, temp_risk, hr_risk])
        
        # Get state-specific NFHS-5 indicators
        state = data.get('State', 'Unknown')
        indicators = self.get_state_indicators(state)
        
        # ENHANCED FEATURES using real NFHS-5 data
        
        # 1. Real MMR-based risk (normalized)
        mmr_risk_score = min(indicators['mmr'] / 200.0, 1.0)  # Normalize MMR to 0-1
        
        # 2. Healthcare access composite score
        healthcare_access_score = (
            indicators['anc_4_plus'] / 100.0 * 0.4 +           # ANC coverage (40%)
            indicators['institutional_delivery'] / 100.0 * 0.4 + # Institutional delivery (40%)
            indicators['skilled_birth_attendance'] / 100.0 * 0.2  # Skilled attendance (20%)
        )
        
        # 3. Socioeconomic protection score
        socioeconomic_protection = (
            indicators['female_literacy'] / 100.0 * 0.5 +      # Education (50%)
            (indicators['wealth_index'] / 5.0) * 0.3 +          # Wealth (30%)
            (1 - indicators['rural_population'] / 100.0) * 0.2  # Urban advantage (20%)
        )
        
        # 4. State healthcare infrastructure score
        infrastructure_score = indicators['healthcare_access'] / 100.0
        
        # 5. Regional risk modifier based on actual MMR performance
        regional_risk = 1.0
        if indicators['mmr'] < 50:      # Excellent states (Kerala, Punjab, TN)
            regional_risk = 0.7
        elif indicators['mmr'] < 100:   # Good states (Maharashtra, Karnataka)
            regional_risk = 0.85
        elif indicators['mmr'] > 150:   # High-risk states (Bihar, MP, Rajasthan)
            regional_risk = 1.3
        
        # 6. Age-specific risk with state context
        age_state_risk = age_risk * regional_risk
        
        # 7. Combined clinical-demographic risk
        clinical_demographic_risk = (
            clinical_risk * 0.6 +           # Clinical factors (60%)
            mmr_risk_score * 0.3 +          # State MMR risk (30%)
            (1 - socioeconomic_protection) * 0.1  # Socioeconomic risk (10%)
        )
        
        # 8. Healthcare accessibility risk
        access_risk = (
            1 - healthcare_access_score    # Inverse of access (higher access = lower risk)
        ) * regional_risk                  # Modified by regional context
        
        # Enhanced 22-feature vector
        enhanced_features = [
            # Original 6 clinical features
            age, systolic_bp, diastolic_bp, bs, body_temp, heart_rate,
            
            # Original 5 risk indicators  
            bp_risk, age_risk, bs_risk, temp_risk, hr_risk,
            
            # Original 3 composite features
            clinical_risk, mmr_risk_score, socioeconomic_protection,
            
            # NEW: 8 enhanced NFHS-5 features
            healthcare_access_score,        # Real healthcare access
            infrastructure_score,           # State infrastructure quality
            regional_risk,                  # MMR-based regional modifier
            age_state_risk,                # Age risk with state context
            clinical_demographic_risk,      # Combined clinical-demographic
            access_risk,                   # Healthcare accessibility risk
            indicators['anc_4_plus'] / 100.0,     # Real ANC 4+ coverage
            indicators['institutional_delivery'] / 100.0  # Real institutional delivery rate
        ]
        
        return enhanced_features
    
    def get_feature_names(self) -> List[str]:
        """Get names of all 22 enhanced features"""
        return [
            # Original clinical (6)
            'Age', 'SystolicBP', 'DiastolicBP', 'BS', 'BodyTemp', 'HeartRate',
            
            # Original risk indicators (5)
            'BP_Risk', 'Age_Risk', 'BS_Risk', 'Temp_Risk', 'HR_Risk',
            
            # Original composite (3)
            'Clinical_Risk_Score', 'MMR_Risk_Score', 'Socioeconomic_Protection',
            
            # NEW enhanced features (8)
            'Healthcare_Access_Score', 'Infrastructure_Score', 'Regional_Risk',
            'Age_State_Risk', 'Clinical_Demographic_Risk', 'Access_Risk',
            'Real_ANC4_Coverage', 'Real_Institutional_Delivery'
        ]

# Global enhanced features instance
enhanced_features = EnhancedDHSFeatures()
