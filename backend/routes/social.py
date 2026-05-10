from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
try:
    from backend.core.models import db, User, Story
    from backend.core.notifications import create_notification
except ImportError:
    from core.models import db, User, Story
    from core.notifications import create_notification

bp = Blueprint('social', __name__)

@bp.route('/follow/<username>', methods=['POST'])
@login_required
def follow_user(username):
    """Ακολούθησε έναν χρήστη"""
    try:
        user_to_follow = User.query.filter_by(username=username).first()
        if not user_to_follow:
            return jsonify({"success": False, "error": "Ο χρήστης δεν βρέθηκε"}), 404

        if user_to_follow.id == current_user.id:
            return jsonify({"success": False, "error": "Δεν μπορείτε να ακολουθήσετε τον εαυτό σας"}), 400

        if current_user.is_following(user_to_follow):
            return jsonify({"success": False, "error": "Ακολουθείτε ήδη αυτόν τον χρήστη"}), 400

        current_user.follow(user_to_follow)
        create_notification(
            user_to_follow.id,
            'follow',
            f'Ο χρήστης {current_user.username} σας ακολούθησε.',
            requester_user_id=current_user.id
        )
        db.session.commit()

        return jsonify({
            "success": True,
            "message": f"Ακολουθείτε τώρα τον χρήστη {username}!",
            "action": "followed",
            "followers_count": user_to_follow.followers.count()
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Σφάλμα κατά την παρακολούθηση: {str(e)}"
        }), 500

@bp.route('/unfollow/<username>', methods=['POST'])
@login_required
def unfollow_user(username):
    """Σταμάτησε να ακολουθείς έναν χρήστη"""
    try:
        user_to_unfollow = User.query.filter_by(username=username).first()
        if not user_to_unfollow:
            return jsonify({"success": False, "error": "Ο χρήστης δεν βρέθηκε"}), 404

        if not current_user.is_following(user_to_unfollow):
            return jsonify({"success": False, "error": "Δεν ακολουθείτε αυτόν τον χρήστη"}), 400

        current_user.unfollow(user_to_unfollow)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": f"Σταματήσατε να ακολουθείτε τον χρήστη {username}",
            "action": "unfollowed",
            "followers_count": user_to_unfollow.followers.count()
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Σφάλμα κατά την διακοπή παρακολούθησης: {str(e)}"
        }), 500

@bp.route('/followers')
@login_required
def followers():
    """View and manage followers"""
    followers_list = current_user.followers.all()
    return render_template('followers.html', followers=followers_list)

@bp.route('/following')
@login_required
def following():
    """View users that the current user is following"""
    following_list = current_user.followed.all()
    return render_template('following.html', following=following_list)

@bp.route('/favorite_story/<int:story_id>', methods=['POST'])
@login_required
def favorite_story(story_id):
    """Add a story to user's favorites"""
    try:
        story = Story.query.get_or_404(story_id)

        if current_user.has_favorited(story):
            return jsonify({"success": False, "error": "Η ιστορία είναι ήδη στα αγαπημένα σας"}), 400

        current_user.add_favorite(story)
        if story.author.id != current_user.id:
            create_notification(
                story.author.id,
                'favorite',
                f'Ο χρήστης {current_user.username} έβαλε την ιστορία σας "{story.title}" στα αγαπημένα.',
                story_id=story.id,
                requester_user_id=current_user.id
            )
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Η ιστορία προστέθηκε στα αγαπημένα!",
            "action": "added"
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Σφάλμα κατά την προσθήκη στα αγαπημένα: {str(e)}"
        }), 500

@bp.route('/unfavorite_story/<int:story_id>', methods=['POST'])
@login_required
def unfavorite_story(story_id):
    """Remove a story from user's favorites"""
    try:
        story = Story.query.get_or_404(story_id)

        if not current_user.has_favorited(story):
            return jsonify({"success": False, "error": "Η ιστορία δεν είναι στα αγαπημένα σας"}), 400

        current_user.remove_favorite(story)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Η ιστορία αφαιρέθηκε από τα αγαπημένα!",
            "action": "removed"
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": f"Σφάλμα κατά την αφαίρεση από τα αγαπημένα: {str(e)}"
        }), 500

@bp.route('/remove_follower/<username>', methods=['POST'])
@login_required
def remove_follower(username):
    """Remove a follower"""
    try:
        follower_to_remove = User.query.filter_by(username=username).first()
        if not follower_to_remove:
            return jsonify({"error": "Ο χρήστης δεν βρέθηκε", "success": False}), 404

        if follower_to_remove not in current_user.followers:
            return jsonify({"error": "Αυτός ο χρήστης δεν σας ακολουθεί", "success": False}), 400

        current_user.followers.remove(follower_to_remove)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": f"Αφαιρέθηκε ο ακόλουθος {username}",
            "action": "removed",
            "followers_count": current_user.followers.count()
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "error": f"Σφάλμα κατά την αφαίρεση: {str(e)}",
            "success": False
        }), 500
