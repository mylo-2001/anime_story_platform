"""Helper to notify followers (used by routes)."""
import logging
try:
    from backend.core.models import db, Notification
except ImportError:
    from core.models import db, Notification

logger = logging.getLogger(__name__)


def create_notification(user_id, notification_type, message, story_id=None, universe_id=None, requester_user_id=None):
    if not user_id:
        return None

    notification = Notification(
        user_id=user_id,
        type=notification_type,
        message=message,
        related_story_id=story_id,
        related_universe_id=universe_id,
        requester_user_id=requester_user_id,
    )
    db.session.add(notification)
    return notification


def notify_followers(user, notification_type, message, story_id=None):
    """
    Στέλνει ειδοποιήσεις σε όλους τους followers ενός χρήστη.
    """
    try:
        followers_list = user.followers.all()
        for follower in followers_list:
            create_notification(
                follower.id,
                notification_type,
                message,
                story_id=story_id,
                requester_user_id=user.id,
            )
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.error("Error sending notifications to followers: %s", e)
