# MataGuard AI v2.0 - Quick Deployment Guide

## Quick Start

### Step 1: Install Dependencies
pip install -r requirements.txt

### Step 2: Start API Server
python simple_api.py

### Step 3: Test Health Check
curl http://localhost:5000/health

### Step 4: Test Prediction
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d "{\"Age\": 28, \"SystolicBP\": 140, \"DiastolicBP\": 90, \"BS\": 10, \"HeartRate\": 75}"

## API Endpoints

- GET /health - Health check
- POST /predict - Single prediction
- GET / - API documentation

## Required Input Fields

- Age: Maternal age (years)
- SystolicBP: Systolic blood pressure (mmHg)
- DiastolicBP: Diastolic blood pressure (mmHg)
- BS: Blood sugar (mg/dL)
- HeartRate: Heart rate (bpm)
- BodyTemp: Body temperature (°F) [optional]

## Model Performance

See `README.md` for audited, leak-free performance figures.
Top predictors (by clinical vitals): Blood Sugar, Systolic BP, Age.

> Earlier figures (90.8% F1-Score) were computed on duplicate-inflated data
> and are retired. See `validation_check/final_numbers.md`.

## Support

For technical support, refer to the model documentation.
