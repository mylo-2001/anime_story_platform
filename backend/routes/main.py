import random
from flask import Blueprint, render_template, request
from flask_login import current_user
try:
    from backend.core.models import db, Story, User
except ImportError:
    from core.models import db, Story, User

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    if current_user.is_authenticated:
        # Dashboard Feed for Logged-In Users
        
        # 1. Personalized Feed: Stories from followed users + own stories
        followed_users = current_user.followed.all()
        feed_user_ids = [u.id for u in followed_users]
        feed_user_ids.append(current_user.id)
        
        feed_stories = Story.query.filter(
            Story.user_id.in_(feed_user_ids)
        ).order_by(Story.created_at.desc()).limit(15).all()
        
        # 2. Recommended Users (Who to follow)
        try:
            # func.random() works for SQLite/Postgres. Use it safely.
            recommended_users = User.query.filter(
                User.id.notin_(feed_user_ids)
            ).order_by(db.func.random()).limit(3).all()
        except:
            # Fallback if DB doesn't support random()
            recommended_users = User.query.filter(
                User.id.notin_(feed_user_ids)
            ).limit(10).all()
            random.shuffle(recommended_users)
            recommended_users = recommended_users[:3]
        
        # 3. Simple Stats for the mini-profile
        user_stats = {
            'following': current_user.followed.count(),
            'followers': current_user.followers.count(),
            'stories': Story.query.filter_by(user_id=current_user.id).count()
        }
        
        return render_template('index.html', 
                               feed_stories=feed_stories,
                               recommended_users=recommended_users,
                               user_stats=user_stats,
                               dashboard=True)
    else:
        # Public Landing Page
        
        # 1. Trending Stories (Ordered by total views or likes)
        trending_stories = Story.query.filter_by(is_collaborative=False).order_by(
            Story.total_views.desc(), Story.likes.desc()
        ).limit(6).all()
        
        # 2. Top Creators (Users with most stories)
        top_creators = db.session.query(User).outerjoin(Story).group_by(User.id).order_by(
            db.func.count(Story.id).desc()
        ).limit(3).all()
        
        return render_template('index.html', 
                               trending_stories=trending_stories,
                               top_creators=top_creators,
                               dashboard=False)

@bp.route('/explore')
def explore():
    """Explore trending stories, universes, and top rated content"""
    try:
        from backend.core.models import Universe
    except ImportError:
        from core.models import Universe
    # Trending stories: by likes + rating, recent first (only regular stories)
    trending_stories = Story.query.filter_by(is_collaborative=False).order_by(
        Story.likes.desc(),
        Story.rating.desc(),
        Story.created_at.desc()
    ).limit(20).all()

    # Top universes: public ones ordered by creation date
    top_universes = Universe.query.filter_by(is_public=True).order_by(
        Universe.created_at.desc()
    ).limit(10).all()

    # Top 10 stories by rating (only regular stories)
    top_rated_stories = Story.query.filter(
        Story.is_collaborative == False,
        Story.rating_count > 0
    ).order_by(
        Story.rating.desc(),
        Story.rating_count.desc()
    ).limit(10).all()

    return render_template('explore.html',
                         trending_stories=trending_stories,
                         top_universes=top_universes,
                         top_rated_stories=top_rated_stories)

@bp.route('/stories')
def stories():
    """Show all regular (non-collaborative) stories with pagination and filters"""
    page = request.args.get('page', 1, type=int)
    genre = request.args.get('genre', '')
    sort = request.args.get('sort', 'newest')

    # Filter out collaborative stories - show only regular stories
    query = Story.query.filter_by(is_collaborative=False)

    # Filter by genre if specified
    if genre:
        query = query.filter(Story.story_types.ilike(f'%{genre}%'))

    # Sort options
    if sort == 'oldest':
        query = query.order_by(Story.created_at.asc())
    elif sort == 'rating':
        query = query.order_by(Story.rating.desc(), Story.created_at.desc())
    else:  # newest
        query = query.order_by(Story.created_at.desc())

    # Paginate results
    stories_paginated = query.paginate(page=page, per_page=12, error_out=False)

    # Get all unique genres for filter dropdown
    all_genres = db.session.query(Story.story_types).distinct().all()
    genres = []
    for g in all_genres:
        if g[0]:
            genres.extend([genre.strip() for genre in g[0].split(',') if genre.strip()])
    genres = sorted(list(set(genres)))

    return render_template('stories.html', stories=stories_paginated, genres=genres, current_genre=genre)

@bp.route('/collaborative_stories')
def collaborative_stories():
    """Show collaborative stories that can be continued by anyone"""
    collaborative_stories = Story.query.filter_by(is_collaborative=True).order_by(Story.created_at.desc()).all()
    return render_template('collaborative_stories.html', stories=collaborative_stories)
