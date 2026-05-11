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


def notify_new_chapter(story, writer, chapter_title):
    """
    Ειδοποιεί για νέο κεφάλαιο: τον συγγραφέα της ιστορίας (αν δεν είναι ο writer),
    τους υπόλοιπους συνεργάτες, και τους followers του συγγραφέα.
    Το μήνυμα αποδίδει το κεφάλαιο στον χρήστη writer (όποιος έγραψε πραγματικά).
    """
    msg = (
        f'Ο {writer.username} πρόσθεσε νέο κεφάλαιο στην ιστορία "{story.title}": "{chapter_title}"'
    )
    story_id = story.id
    recipient_ids = set()

    if story.author.id != writer.id:
        recipient_ids.add(story.author.id)

    if getattr(story, "is_collaborative", False):
        for collab in story.collaborators.all():
            if collab.id != writer.id:
                recipient_ids.add(collab.id)

    for follower in story.author.followers.all():
        if follower.id != writer.id:
            recipient_ids.add(follower.id)

    if not recipient_ids:
        return

    try:
        for uid in recipient_ids:
            create_notification(
                uid,
                "new_chapter",
                msg,
                story_id=story_id,
                requester_user_id=writer.id,
            )
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.error("Error notifying new chapter: %s", e)
