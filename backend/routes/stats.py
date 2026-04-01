from flask import Blueprint, render_template, jsonify
try:
    from backend.core.models import db, User, Story
except ImportError:
    from core.models import db, User, Story

bp = Blueprint('stats', __name__)

@bp.route('/author_stats/<username>')
def author_stats(username):
    """Show detailed statistics for an author"""
    user = User.query.filter_by(username=username).first_or_404()

    # Calculate statistics
    total_stories = Story.query.filter_by(user_id=user.id).count()
    total_words = db.session.query(db.func.sum(Story.total_words)).filter_by(user_id=user.id).scalar() or 0
    total_views = db.session.query(db.func.sum(Story.total_views)).filter_by(user_id=user.id).scalar() or 0
    avg_rating = db.session.query(db.func.avg(Story.rating)).filter(Story.user_id == user.id, Story.rating_count > 0).scalar() or 0

    # Top stories by views
    top_stories = Story.query.filter_by(user_id=user.id).order_by(Story.total_views.desc()).limit(5).all()

    # Most popular character (simplified - would need character extraction)
    # For now, just show most liked story
    most_liked_story = Story.query.filter_by(user_id=user.id).order_by(Story.likes.desc()).first()

    # Reading time stats
    avg_reading_time = db.session.query(db.func.avg(Story.avg_reading_time)).filter_by(user_id=user.id).scalar() or 0

    return render_template('author_stats.html', user=user, total_stories=total_stories,
                         total_words=total_words, total_views=total_views, avg_rating=avg_rating,
                         top_stories=top_stories, most_liked_story=most_liked_story,
                         avg_reading_time=avg_reading_time)

@bp.route('/api/user_stats/<username>')
def api_user_stats(username):
    """API to get user stats including total hours"""
    user = User.query.filter_by(username=username).first_or_404()
    return jsonify({
        'total_hours': round(user.total_hours, 1),
        'stories_count': len(user.stories),
        'followers_count': user.followers.count(),
        'following_count': user.followed.count(),
        'xp': user.xp,
        'level': user.level
    })

@bp.route('/api/leaderboard')
def api_leaderboard():
    """API to get leaderboard data"""
    top_stories = Story.query.order_by(Story.likes.desc()).limit(10).all()
    top_xp_users = User.query.order_by(User.xp.desc()).limit(10).all()
    top_hours_users = User.query.order_by(User.total_hours.desc()).limit(10).all()
    return jsonify({
        'top_stories': [{'id': s.id, 'title': s.title, 'author': s.author.username, 'rating': s.rating} for s in top_stories],
        'top_xp_users': [{'username': u.username, 'xp': u.xp, 'level': u.level, 'total_hours': round(u.total_hours, 1)} for u in top_xp_users],
        'top_hours_users': [{'username': u.username, 'xp': u.xp, 'level': u.level, 'total_hours': round(u.total_hours, 1)} for u in top_hours_users]
    })
