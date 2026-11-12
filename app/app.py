from flask import Flask, request, jsonify, session, render_template, redirect, url_for
from flask_session import Session
from flask_cors import CORS
import sys
import os
import logging
from datetime import datetime, timedelta

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

try:
    from predict import predict_risk, validate_input
    from config import FEATURE_NAMES, INDIAN_STATES
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure Phase 2 files are in src/ directory")

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'mata-guard-dev-key-change-in-prod')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_PERMANENT'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)

# Enable CORS for API endpoints
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Session setup
Session(app)

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = app.logger

@app.route('/')
def home():
    """Landing page"""
    return render_template('index.html')

@app.route('/login')
def login():
    """Login/Guest access page"""
    return render_template('login.html')

@app.route('/assessment')
def assessment():
    """Assessment form page"""
    return render_template('assessment.html', states=INDIAN_STATES)

@app.route('/results')
def results():
    """Results display page"""
    # Get latest result from session or URL params
    latest_result = session.get('latest_result', {})
    if not latest_result:
        return redirect(url_for('assessment'))
    return render_template('results.html', result=latest_result)

@app.route('/resources')
def resources():
    """Health resources page"""
    return render_template('resources.html')

@app.route('/profile')
def profile():
    """User profile and history"""
    history = session.get('history', [])
    return render_template('profile.html', history=history)

# API Endpoints
@app.route('/api/predict', methods=['POST'])
def predict_endpoint():
    """Main prediction API endpoint"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        logger.info(f"Prediction request: {data}")
        
        # Validate input
        validation_error = validate_input(data)
        if validation_error:
            return jsonify({'error': validation_error}), 400
        
        # Make prediction
        result = predict_risk(data)
        
        # Add timestamp
        result['timestamp'] = datetime.now().isoformat()
        
        # Save to session history
        if 'history' not in session:
            session['history'] = []
        
        session['history'].append(result)
        session['latest_result'] = result
        session.modified = True
        
        # Limit history to last 10 assessments
        if len(session['history']) > 10:
            session['history'] = session['history'][-10:]
        
        logger.info(f"Prediction successful: {result.get('risk_level', 'unknown')}")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        return jsonify({'error': 'Internal server error. Please try again.'}), 500

@app.route('/api/history')
def get_history():
    """Get user's assessment history"""
    history = session.get('history', [])
    return jsonify({'history': history, 'count': len(history)})

@app.route('/api/guest-login', methods=['POST'])
def guest_login():
    """Simple guest login (no authentication)"""
    session['user_type'] = 'guest'
    session['login_time'] = datetime.now().isoformat()
    return jsonify({'status': 'success', 'message': 'Guest access granted'})

@app.route('/api/health')
def health_check():
    """API health check"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    
    print("=> Starting MataGuard AI WebApp")
    print(f"=> Server: http://localhost:{port}")
    print(f"=> Debug mode: {debug}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
