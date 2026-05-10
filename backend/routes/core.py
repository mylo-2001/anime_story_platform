import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, session, redirect, flash, render_template, url_for
from flask_wtf.csrf import CSRFError
from flask_login import current_user
try:
    from backend.core.models import db
except ImportError:
    from core.models import db

logger = logging.getLogger(__name__)

bp = Blueprint('core', __name__)

@bp.after_app_request
def set_security_headers(response):
    """Add security headers to all responses"""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    # HSTS only for HTTPS
    if request.is_secure:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    return response

@bp.before_app_request
def make_session_permanent():
    session.permanent = True

@bp.before_app_request
def update_last_seen():
    """Update last seen timestamp and accumulate total hours for authenticated users"""
    # Skip DB writes for static file requests
    from flask import request as _req
    if _req.endpoint and _req.endpoint.startswith('static'):
        return
    # Make session permanent to persist theme preference
    session.permanent = True
    if current_user.is_authenticated:
        now = datetime.utcnow()
        if current_user.last_seen:
            # Calculate time spent since last request (in hours)
            time_diff = (now - current_user.last_seen).total_seconds() / 3600.0
            # Cap at 24 hours to avoid excessive accumulation for inactive sessions
            if time_diff <= 24.0:
                if current_user.total_hours is None:
                    current_user.total_hours = 0.0
                current_user.total_hours += time_diff
        current_user.last_seen = now
        db.session.commit()


@bp.app_errorhandler(404)
def not_found_error(error):
    logger.warning(f'404 error: {request.url}')
    return render_template('404.html'), 404

# @bp.app_errorhandler(500)
# def internal_error(error):
#     db.session.rollback()
#     import traceback
#     exc_str = traceback.format_exc()
#     logger.error(f'500 error: {str(error)}\n{exc_str}')
#     return str(error) + "\n" + exc_str, 500

@bp.app_errorhandler(CSRFError)
def handle_csrf_error(e):
    logger.warning(f'CSRF error: {str(e)}, endpoint: {request.endpoint}, method: {request.method}')
    is_ajax = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or request.form.get('ajax') == '1'
    )
    if is_ajax:
        return jsonify({
            'success': False,
            'error': 'Το αίτημά σας έληξε. Κάντε ανανέωση σελίδας και δοκιμάστε ξανά.'
        }), 400
    flash('Το αίτημά σας έχει λήξει. Παρακαλώ ανανεώστε τη σελίδα και δοκιμάστε ξανά.', 'error')
    # Redirect to the same page if it's a GET request
    if request.method == 'GET':
        return redirect(request.url)
    # For POST requests, redirect based on the endpoint
    if request.endpoint in ['auth.login', 'auth.register', 'stories.select_story_options']:
        return redirect(url_for(request.endpoint))
    if request.endpoint == 'universes.create_universe':
        return redirect(url_for('universes.create_universe'))
    if request.endpoint == 'universes.edit_universe':
        universe_id = request.view_args.get('universe_id') if request.view_args else None
        if universe_id:
            return redirect(url_for('universes.edit_universe', universe_id=universe_id))
        return redirect(url_for('universes.my_universes'))
    # For story_detail POST requests (comments, likes, ratings), redirect back to story
    if request.endpoint == 'stories.story_detail':
        story_id = request.view_args.get('story_id') if request.view_args else None
        if story_id:
            return redirect(url_for('stories.story_detail', story_id=story_id))
    # For other POST requests, redirect to index
    return redirect(url_for('main.index'))

@bp.route('/health')
def health_check():
    """Health check endpoint for monitoring and load balancers"""
    try:
        # Check database connection
        db.session.execute(db.text('SELECT 1'))
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
    except Exception as e:
        logger.error(f'Health check failed: {str(e)}')
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 503
