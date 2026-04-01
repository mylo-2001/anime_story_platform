import logging
from urllib.parse import parse_qs
from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
try:
    from backend.core.models import User, Story
except ImportError:
    from core.models import User, Story

logger = logging.getLogger(__name__)

bp = Blueprint('search', __name__)

def _get_query_param_safe(key, default=''):
    raw_qs = request.query_string or b''
    if isinstance(raw_qs, bytes):
        raw_qs = raw_qs.decode('utf-8', errors='ignore')
    params = parse_qs(raw_qs, keep_blank_values=True, encoding='utf-8', errors='ignore')
    values = params.get(key)
    if not values:
        return default
    return values[0]

@bp.route('/search')
@login_required
def search():
    """Search for users or stories"""
    query = _get_query_param_safe('q', '').strip()
    search_type = _get_query_param_safe('search_type', 'users')
    genre = _get_query_param_safe('genre', '').strip()

    logger.info(f"Search request - query: '{query}', search_type: '{search_type}', genre: '{genre}'")

    users = []
    stories = []

    if search_type == 'users':
        # Filter out the current user from results
        if query:
            try:
                users = User.query.filter(User.username.ilike(f'%{query}%')).filter(User.id != current_user.id).limit(20).all()
                logger.info(f"Search for users with query '{query}': found {len(users)} users")
                if users:
                    logger.info(f"Users found: {[u.username for u in users[:5]]}")
            except Exception as e:
                logger.error(f"Error searching for users: {str(e)}")
                users = []
        else:
            logger.info("No query provided for user search")
    elif search_type == 'stories':
        q = Story.query
        if genre:
            q = q.filter(Story.story_types.ilike(f'%{genre}%'))
        if query:
            q = q.filter((Story.title.ilike(f'%{query}%')) | (Story.content.ilike(f'%{query}%')) | (Story.story_types.ilike(f'%{query}%')))
        stories = q.order_by(Story.created_at.desc()).limit(20).all()

    return render_template('search.html', users=users, stories=stories, query=query, search_type=search_type, genre=genre)
