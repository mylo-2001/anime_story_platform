from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
try:
    from backend.core.models import db
except ImportError:
    from core.models import db

bp = Blueprint('presence', __name__)

@bp.route('/update_online_status', methods=['POST'])
@login_required
def update_online_status():
    """Update user's online status"""
    try:
        data = request.get_json()
        status = data.get('online', True)

        current_user.is_online = status
        current_user.last_seen = datetime.utcnow()
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Online status updated",
            "is_online": status
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "error": f"Error updating status: {str(e)}",
            "success": False
        }), 500

@bp.route('/get_online_users')
@login_required
def get_online_users():
    """Get online status of users"""
    try:
        # Get users that current user follows or is followed by
        followed_users = current_user.followed.all()
        followers_users = current_user.followers.all()

        # Combine and get unique users
        all_users = list(set(followed_users + followers_users))

        online_data = []
        for user in all_users:
            online_data.append({
                'id': user.id,
                'username': user.username,
                'is_online': user.is_online,
                'last_seen': user.last_seen.strftime('%H:%M') if user.last_seen else 'Ποτέ'
            })

        return jsonify({
            "success": True,
            "online_users": online_data
        })

    except Exception as e:
        return jsonify({
            "error": f"Error getting online users: {str(e)}",
            "success": False
        }), 500
