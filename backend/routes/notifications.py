from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
try:
    from backend.core.models import db, Notification, User
except ImportError:
    from core.models import db, Notification, User

bp = Blueprint('notifications', __name__)

@bp.route('/notifications')
@login_required
def notifications():
    """Show user notifications"""
    user_notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    requester_ids = {
        notification.requester_user_id
        for notification in user_notifications
        if notification.requester_user_id
    }
    requester_users = {
        user.id: user
        for user in User.query.filter(User.id.in_(requester_ids)).all()
    } if requester_ids else {}
    return render_template('notifications.html', notifications=user_notifications, requester_users=requester_users)

@bp.route('/mark_notification_read/<int:notification_id>', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    """Mark a notification as read"""
    notification = Notification.query.get_or_404(notification_id)

    if notification.user_id != current_user.id:
        return jsonify({"error": "Unauthorized", "success": False}), 403

    notification.read = True
    db.session.commit()

    return jsonify({"success": True})

@bp.route('/mark_all_notifications_read', methods=['POST'])
@login_required
def mark_all_notifications_read():
    """Mark all notifications as read for current user."""
    Notification.query.filter_by(user_id=current_user.id, read=False).update({'read': True})
    db.session.commit()
    return jsonify({"success": True})
