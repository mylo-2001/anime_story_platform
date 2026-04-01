"""Helper to notify followers (used by routes)."""
import logging
try:
    from backend.core.models import db, Notification
except ImportError:
    from core.models import db, Notification

logger = logging.getLogger(__name__)


def notify_followers(user, notification_type, message, story_id=None):
    """
    Στέλνει ειδοποιήσεις σε όλους τους followers ενός χρήστη.
    """
    try:
        followers_list = user.followers.all()
        for follower in followers_list:
            n = Notification(
                user_id=follower.id,
                type=notification_type,
                message=message,
                related_story_id=story_id,
            )
            db.session.add(n)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.error("Error sending notifications to followers: %s", e)
