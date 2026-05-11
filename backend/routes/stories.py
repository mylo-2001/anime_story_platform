"""
Story Management Routes - Story CRUD, AI features, favorites
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from types import SimpleNamespace
import json
import re
from sqlalchemy import func
from google import genai
try:
    from backend.core.models import (
        db, User, Universe, UniverseMembership, Story, Comment, Rating,
        ChapterRating, Poll, Tag, StoryView, StoryChapter, Notification
    )
    from backend.core.notifications import notify_followers, create_notification, notify_new_chapter
    from backend.core.ai_prompts import prompt_manager, response_cache, get_cache_key
except ImportError:
    from core.models import (
        db, User, Universe, UniverseMembership, Story, Comment, Rating,
        ChapterRating, Poll, Tag, StoryView, StoryChapter, Notification
    )
    from core.notifications import notify_followers, create_notification, notify_new_chapter
    from core.ai_prompts import prompt_manager, response_cache, get_cache_key

bp = Blueprint('stories', __name__)

def _is_ajax_request():
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or request.form.get('ajax') == '1'
    )


def _expects_json_response():
    accept_header = (request.headers.get('Accept') or '').lower()
    return _is_ajax_request() or 'application/json' in accept_header

def _request_user():
    if current_user.is_authenticated:
        return current_user
    user_id = session.get('_user_id')
    if not user_id:
        return None
    try:
        return User.query.get(int(user_id))
    except (TypeError, ValueError):
        return None

def _can_continue_story(story, user):
    if story.author.id == user.id:
        return True
    if not story.is_collaborative:
        return False
    if story.collaborators.count() == 0:
        return True
    return story.collaborators.filter(User.id == user.id).first() is not None

@bp.route('/story/<int:story_id>/chapter/<int:chapter_number>')
def chapter_detail(story_id, chapter_number):
    story = Story.query.get_or_404(story_id)
    chapter = StoryChapter.query.filter_by(story_id=story_id, chapter_number=chapter_number).first_or_404()

    # Record view (deduplicated: once per user per hour)
    if current_user.is_authenticated:
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        if not StoryView.query.filter(
            StoryView.story_id == story.id,
            StoryView.user_id == current_user.id,
            StoryView.view_date >= one_hour_ago
        ).first():
            db.session.add(StoryView(story_id=story.id, user_id=current_user.id))
            story.total_views += 1
            db.session.commit()
    else:
        db.session.add(StoryView(story_id=story.id))
        story.total_views += 1
        db.session.commit()

    # Get total chapters for navigation
    total_chapters = StoryChapter.query.filter_by(story_id=story_id).count()

    # Determine next and previous chapter numbers
    next_chapter = chapter_number + 1 if chapter_number < total_chapters else None
    prev_chapter = chapter_number - 1 if chapter_number > 1 else None

    return render_template('chapter.html', story=story, chapter=chapter,
                         next_chapter=next_chapter, prev_chapter=prev_chapter,
                         total_chapters=total_chapters)

@bp.route('/story/<int:story_id>', methods=['GET','POST'])
def story_detail(story_id):
    story = Story.query.get_or_404(story_id)

    # Record view (deduplicated: once per user per hour)
    if current_user.is_authenticated:
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        if not StoryView.query.filter(
            StoryView.story_id == story.id,
            StoryView.user_id == current_user.id,
            StoryView.view_date >= one_hour_ago
        ).first():
            db.session.add(StoryView(story_id=story.id, user_id=current_user.id))
            story.total_views += 1
            db.session.commit()
    else:
        db.session.add(StoryView(story_id=story.id))
        story.total_views += 1
        db.session.commit()

    # Get first chapter for navigation
    first_chapter = StoryChapter.query.filter_by(story_id=story_id).order_by(StoryChapter.chapter_number).first()
    total_chapters = StoryChapter.query.filter_by(story_id=story_id).count()

    active_user = _request_user() if request.method == 'POST' else None

    if request.method == 'POST' and active_user:
        action = request.form.get('action')
        is_ajax = _expects_json_response()
        if action == 'like':
            if active_user.has_liked(story):
                active_user.remove_like(story)
                story.likes = max(0, (story.likes or 0) - 1)
                db.session.commit()
                if is_ajax:
                    return jsonify({
                        "success": True,
                        "liked": False,
                        "likes": story.likes,
                        "message": "Like removed"
                    })
                flash('Αφαιρέσατε το like από την ιστορία!')
            else:
                active_user.add_like(story)
                story.likes = (story.likes or 0) + 1
                if story.author.id != active_user.id:
                    create_notification(
                        story.author.id,
                        'like',
                        f'Ο χρήστης {active_user.username} πάτησε like στην ιστορία σας "{story.title}".',
                        story_id=story.id,
                        requester_user_id=active_user.id
                    )
                db.session.commit()
                if is_ajax:
                    return jsonify({
                        "success": True,
                        "liked": True,
                        "likes": story.likes,
                        "message": "Liked"
                    })
                flash('Σας άρεσε η ιστορία!')
        elif action == 'comment':
            comment_text = request.form.get('comment', '').strip()
            from flask import current_app
            current_app.logger.info(f"Comment submission - text: '{comment_text[:50]}...', user: {active_user.username}, story_id: {story_id}")
            if comment_text:
                try:
                    comment = Comment(
                        text=comment_text,
                        author=active_user,
                        story=story
                    )
                    db.session.add(comment)
                    db.session.commit()

                    # Award XP for commenting
                    active_user.xp += 10
                    active_user.update_level()
                    active_user.check_award_badges()
                    db.session.commit()

                    from flask import current_app
                    current_app.logger.info(f"Comment added successfully by {active_user.username}")
                    if is_ajax:
                        return jsonify({
                            "success": True,
                            "message": "Το σχόλιό σας δημοσιεύτηκε επιτυχώς!",
                            "comment": {
                                "text": comment.text,
                                "author": active_user.username
                            }
                        })
                    flash('Το σχόλιό σας δημοσιεύτηκε επιτυχώς!')
                    return redirect(url_for('stories.story_detail', story_id=story_id))
                except Exception as e:
                    from flask import current_app
                    current_app.logger.error(f"Error adding comment: {str(e)}")
                    db.session.rollback()
                    if is_ajax:
                        return jsonify({
                            "success": False,
                            "error": "Σφάλμα κατά τη δημοσίευση του σχολίου. Παρακαλώ δοκιμάστε ξανά."
                        }), 500
                    flash('Σφάλμα κατά τη δημοσίευση του σχολίου. Παρακαλώ δοκιμάστε ξανά.', 'error')
            else:
                from flask import current_app
                current_app.logger.warning(f"Empty comment submitted by {active_user.username}")
                if is_ajax:
                    return jsonify({
                        "success": False,
                        "error": "Το σχόλιο δεν μπορεί να είναι κενό."
                    }), 400
                flash('Το σχόλιο δεν μπορεί να είναι κενό.', 'error')
        elif action == 'rate':
            rating = request.form.get('rating')
            if rating and rating.isdigit():
                rating = int(rating)
                if 1 <= rating <= 10:
                    # Check if user already rated this story
                    existing_rating = Rating.query.filter_by(
                        user_id=active_user.id,
                        story_id=story_id
                    ).first()

                    if existing_rating:
                        # Update existing rating
                        old_rating = existing_rating.rating
                        existing_rating.rating = rating
                        # Update story rating: remove old rating and add new one
                        story.rating = ((story.rating * story.rating_count) - old_rating + rating) / story.rating_count
                    else:
                        # Add new rating
                        new_rating = Rating(
                            rating=rating,
                            user=active_user,
                            story=story
                        )
                        db.session.add(new_rating)
                        story.rating_count += 1
                        story.rating = ((story.rating * (story.rating_count - 1)) + rating) / story.rating_count

                    if story.author.id != active_user.id:
                        create_notification(
                            story.author.id,
                            'rating',
                            f'Η ιστορία σας "{story.title}" βαθμολογήθηκε με {rating}/10 από τον χρήστη {active_user.username}. Συνολικά: {story.rating_count} αξιολογήσεις.',
                            story_id=story.id,
                            requester_user_id=active_user.id
                        )

                    db.session.commit()
                    if is_ajax:
                        return jsonify({
                            "success": True,
                            "rating": round(story.rating or 0, 1),
                            "rating_count": story.rating_count,
                            "user_rating": rating,
                            "message": "Rating saved"
                        })
                    flash(f'Βαθμολογήσατε την ιστορία με {rating}/10!')
                    return redirect(url_for('stories.story_detail', story_id=story_id))
            if is_ajax:
                return jsonify({"success": False, "error": "Invalid rating"}), 400
        elif action == 'rate_chapter':
            chapter_id = request.form.get('chapter_id', type=int)
            rating = request.form.get('chapter_rating')
            if chapter_id and rating and rating.isdigit():
                rating = int(rating)
                if 1 <= rating <= 10:
                    chapter = StoryChapter.query.filter_by(id=chapter_id, story_id=story_id).first()
                    if chapter:
                        # Check if user already rated this chapter
                        existing_rating = ChapterRating.query.filter_by(
                            user_id=active_user.id,
                            chapter_id=chapter_id
                        ).first()

                        if existing_rating:
                            flash('Έχετε ήδη βαθμολογήσει αυτό το κεφάλαιο!')
                        else:
                            # Add new chapter rating
                            new_rating = ChapterRating(
                                rating=rating,
                                user=active_user,
                                chapter=chapter
                            )
                            db.session.add(new_rating)
                            db.session.commit()
                            flash(f'Βαθμολογήσατε το κεφάλαιο "{chapter.title}" με {rating}/10!')
                            return redirect(url_for('stories.story_detail', story_id=story_id))
        elif action == 'vote_poll':
            # Handle poll voting
            if story.poll:
                vote = request.form.get('vote')
                if vote in ['option_a', 'option_b']:
                    # Check if user already voted
                    voters_list = json.loads(story.poll.voters) if story.poll.voters else []
                    if active_user.id not in voters_list:
                        if vote == 'option_a':
                            story.poll.votes_a += 1
                        else:
                            story.poll.votes_b += 1
                        voters_list.append(active_user.id)
                        story.poll.voters = json.dumps(voters_list)
                        db.session.commit()
                        flash('Η ψήφος σας καταχωρήθηκε!')
                    else:
                        flash('Έχετε ήδη ψηφίσει σε αυτή τη δημοσκόπηση!')
                    return redirect(url_for('stories.story_detail', story_id=story_id))
        if is_ajax:
            return jsonify({"success": False, "error": "Invalid story action"}), 400
    elif request.method == 'POST' and _is_ajax_request():
        return jsonify({"success": False, "error": "Please log in again before rating."}), 401
    return render_template('story.html', story=story, first_chapter=first_chapter, total_chapters=total_chapters)

@bp.route('/select_story_options', methods=['GET', 'POST'])
@login_required
def select_story_options():
    # Ensure session is permanent for CSRF token validation
    session.permanent = True
    requested_universe = None
    requested_universe_id = request.args.get('universe_id', type=int)
    if requested_universe_id:
        requested_universe = Universe.query.get(requested_universe_id)
        has_universe_access = bool(
            requested_universe and (
                requested_universe.is_public or
                requested_universe.creator_id == current_user.id or
                UniverseMembership.query.filter_by(
                    universe_id=requested_universe.id,
                    user_id=current_user.id
                ).first()
            )
        )
        if not has_universe_access:
            requested_universe = None
    if request.method == 'POST':
        selections = {
            'story_types': request.form.get('story_types', '').strip(),
            'characters': request.form.get('characters', '').strip(),
            'universe_id': request.form.get('universe_id', ''),
            'tags': request.form.get('tags', '').strip(),
            'collaborators': request.form.get('collaborators', '').strip(),
            'is_collaborative': request.form.get('is_collaborative', '0') == '1',
            'has_poll': request.form.get('has_poll', '0') == '1'
        }
        session['story_selections'] = selections
        return redirect(url_for('stories.new_story'))
    preselect_collab = request.args.get('collab', '0') == '1'
    available_universes = Universe.query.filter(
        (Universe.is_public == True) |
        (Universe.creator_id == current_user.id) |
        Universe.members.any(user_id=current_user.id)
    ).order_by(Universe.name.asc()).all()
    return render_template(
        'select_story_options.html',
        preselect_collab=preselect_collab,
        available_universes=available_universes,
        universe=requested_universe
    )

@bp.route('/new_story', methods=['GET', 'POST'])
@login_required
def new_story():
    selections = session.get('story_selections')
    if not selections:
        universe_id = request.args.get('universe_id')
        if universe_id:
            return redirect(url_for('stories.select_story_options', universe_id=universe_id))
        return redirect(url_for('stories.select_story_options'))
    universe_id = request.args.get('universe_id')
    universe = None
    if universe_id:
        universe = Universe.query.get(int(universe_id))
        if universe and not (
            universe.is_public or
            universe.creator_id == current_user.id or
            UniverseMembership.query.filter_by(universe_id=universe.id, user_id=current_user.id).first()
        ):
            universe = None  # Don't pre-select if not a member
        elif universe:
            selections['universe_id'] = str(universe.id)
            session['story_selections'] = selections
    elif selections.get('universe_id'):
        universe = Universe.query.get(int(selections.get('universe_id')))

    if request.method == 'POST':
        title = request.form['title']
        summary = request.form['summary']
        is_locked = request.form.get('is_locked', '0') == '1'
        is_collaborative = request.form.get('is_collaborative', '0') == '1'
        has_poll = request.form.get('has_poll', '0') == '1'
        story_types_list = request.form.getlist('story_types')
        story_types = ','.join(story_types_list) if story_types_list else 'General'
        characters = request.form.get('characters', '').strip()
        universe_id = request.form.get('universe_id')

        # Use selections from session (prefer non-empty values)
        story_types = selections.get('story_types') or story_types
        characters = selections.get('characters', characters)
        is_collaborative = selections.get('is_collaborative', is_collaborative)
        has_poll = selections.get('has_poll', has_poll)
        universe_id = selections.get('universe_id') or universe_id

        # Validate universe access if universe is selected
        if universe_id:
            universe_id = int(universe_id)
            selected_universe = Universe.query.get(universe_id)
            has_universe_access = bool(
                selected_universe and (
                    selected_universe.is_public or
                    selected_universe.creator_id == current_user.id or
                    UniverseMembership.query.filter_by(universe_id=universe_id, user_id=current_user.id).first()
                )
            )
            if not has_universe_access:
                flash('Δεν είστε μέλος αυτού του σύμπαντος. Δεν μπορείτε να δημιουργήσετε ιστορία εδώ.')
                return redirect(url_for('stories.new_story'))
        if not story_types:
            story_types = 'General'

        story = Story(
            title=title,
            summary=summary,
            content='',  # Clear content as chapters will hold the story content
            author=current_user,
            is_locked=is_locked,
            is_collaborative=is_collaborative,
            story_types=story_types,
            characters=characters,
            universe_id=universe_id
        )
        db.session.add(story)
        db.session.commit()

        # Create first chapter with submitted content
        chapter_title = request.form.get('chapter_1_title', '').strip()
        if not chapter_title:
            chapter_title = 'Κεφάλαιο 1'
        chapter_content = request.form.get('chapter_1_content', '').strip()
        if not chapter_content:
            flash('Παρακαλώ εισάγετε περιεχόμενο για το πρώτο κεφάλαιο.')
            db.session.delete(story)
            db.session.commit()
            return redirect(url_for('stories.new_story'))

        chapter_word_count = len(chapter_content.split())

        first_chapter = StoryChapter(
            story_id=story.id,
            chapter_number=1,
            title=chapter_title,
            content=chapter_content,
            word_count=chapter_word_count
        )
        db.session.add(first_chapter)

        # Update story word count and reading time
        story.total_words = chapter_word_count
        story.avg_reading_time = chapter_word_count / 200.0

        # Handle tags
        tags_input = selections.get('tags', request.form.get('tags', '').strip())
        if tags_input:
            tag_names = [name.strip().lower() for name in tags_input.split(',') if name.strip()]
            for name in tag_names:
                tag = Tag.query.filter_by(name=name).first()
                if not tag:
                    tag = Tag(name=name, category='genre')
                    db.session.add(tag)
                    db.session.commit()  # Flush to get ID
                if tag not in story.tags:
                    story.tags.append(tag)

        # Handle collaborators if story is collaborative
        if is_collaborative:
            # Get collaborators from form or session
            collaborators_input = request.form.get('collaborators', '').strip() or selections.get('collaborators', '').strip()
            if collaborators_input:
                collaborator_usernames = [name.strip() for name in collaborators_input.split(',') if name.strip()]
                for username in collaborator_usernames:
                    collaborator = User.query.filter_by(username=username).first()
                    if collaborator and collaborator.id != current_user.id:
                        if collaborator not in story.collaborators.all():
                            story.collaborators.append(collaborator)

        # Award XP for creating story
        base_xp = 50
        extra_xp = 25 if story.universe_id else 0
        total_xp = base_xp + extra_xp
        current_user.xp += total_xp
        current_user.update_level()
        current_user.check_award_badges()

        # Create notification if story is in a universe
        if story.universe_id:
            universe = Universe.query.get(story.universe_id)
            notification = Notification(
                user_id=current_user.id,
                type='universe_story',
                message=f'Δημιουργήσατε την ιστορία "{story.title}" στο σύμπαν "{universe.name}"! (+{total_xp} XP)'
            )
            db.session.add(notification)
            if universe and universe.creator_id != current_user.id:
                create_notification(
                    universe.creator_id,
                    'universe_story',
                    f'Ο χρήστης {current_user.username} δημιούργησε μια νέα ιστορία στο σύμπαν σας "{universe.name}": "{story.title}".',
                    story_id=story.id,
                    universe_id=universe.id,
                    requester_user_id=current_user.id
                )

        # Notify followers about new story
        notify_followers(
            current_user,
            'new_story',
            f'Ο {current_user.username} δημιούργησε μια νέα ιστορία: "{story.title}"',
            story.id
        )

        # Notify collaborators if any
        if is_collaborative and story.collaborators.count() > 0:
            for collaborator in story.collaborators.all():
                notification = Notification(
                    user_id=collaborator.id,
                    type='collaboration_invite',
                    message=f'Ο {current_user.username} σας προσκάλεσε να συνεργαστείτε στην ιστορία "{story.title}"',
                    related_story_id=story.id,
                    requester_user_id=current_user.id
                )
                db.session.add(notification)

        if has_poll:
            poll_question = request.form.get('poll_question', '').strip()
            option_a = request.form.get('poll_option_a', '').strip()
            option_b = request.form.get('poll_option_b', '').strip()

            if poll_question and option_a and option_b and option_a != option_b:
                poll = Poll(
                    question=poll_question,
                    option_a=option_a,
                    option_b=option_b,
                    story_id=story.id
                )
                db.session.add(poll)
                flash(f'Η ιστορία δημιουργήθηκε με επιτυχία και προστέθηκε δημοσκόπηση! (+{total_xp} XP)')
            else:
                flash(f'Η ιστορία δημιουργήθηκε, αλλά η δημοσκόπηση δεν προστέθηκε λόγω ελλιπών δεδομένων. (+{total_xp} XP)')
        else:
            if story.universe_id:
                flash(f'Η ιστορία δημιουργήθηκε με επιτυχία στο σύμπαν! (+{total_xp} XP)')
            else:
                flash(f'Η ιστορία δημιουργήθηκε με επιτυχία! (+{total_xp} XP)')

        db.session.commit()

        # Clear session after story creation
        session.pop('story_selections', None)

        return redirect(url_for('stories.append_story', story_id=story.id))
    return render_template('new_story.html', universe=universe)

@bp.route('/append_story/<int:story_id>', methods=['GET', 'POST'])
@login_required
def append_story(story_id):
    story = Story.query.get_or_404(story_id)

    # Check permissions
    if not _can_continue_story(story, current_user):
        flash('Μπορείτε να συνεχίσετε μόνο τις δικές σας ιστορίες ή συνεργατικές ιστορίες στις οποίες είστε συνεργάτης!')
        return redirect(url_for('stories.story_detail', story_id=story_id))

    branch_drafts = session.get('branch_drafts', {})
    branch_draft = branch_drafts.get(str(story.id), {})

    query_prefill = request.args.get('prefill', '').strip()
    query_title = request.args.get('chapter_title', '').strip()
    query_chapter_number = request.args.get('chapter_number', type=int)

    if query_prefill:
        branch_draft = {
            'suggestion': query_prefill,
            'chapter_title': query_title,
            'chapter_number': query_chapter_number
        }

    if request.method == 'POST':
        new_content = request.form.get('new_content', '').strip()
        chapter_number = request.form.get('chapter_number', type=int)
        chapter_title = request.form.get('chapter_title', '').strip()

        if new_content:
            # Create a new chapter instead of appending to story content
            chapter = StoryChapter(
                story_id=story.id,
                chapter_number=chapter_number or (len(story.chapters) + 1),
                title=chapter_title or f'Κεφάλαιο {len(story.chapters) + 1}',
                content=new_content
            )
            chapter.word_count = len(new_content.split())
            db.session.add(chapter)

            # Update story word count
            story.total_words += chapter.word_count
            story.avg_reading_time = story.total_words / 200.0

            db.session.commit()

            # Award XP for appending
            current_user.xp += 30
            current_user.update_level()
            current_user.check_award_badges()

            # Notify author, collaborators, and author's followers (correct writer name)
            notify_new_chapter(story, current_user, chapter.title)

            db.session.commit()

            flash('Το νέο κεφάλαιο προστέθηκε επιτυχώς στην ιστορία!')
            if str(story.id) in branch_drafts:
                branch_drafts.pop(str(story.id), None)
                session['branch_drafts'] = branch_drafts
                session.modified = True

            return redirect(url_for('stories.story_detail', story_id=story_id))
        else:
            flash('Παρακαλώ εισάγετε περιεχόμενο για το κεφάλαιο.')

    initial_chapter_number = branch_draft.get('chapter_number')
    if not initial_chapter_number:
        initial_chapter_number = len(story.chapters) + 1 if story.chapters else 2

    return render_template(
        'append_story.html',
        story=story,
        branch_mode=bool(branch_draft),
        initial_new_content=branch_draft.get('suggestion', ''),
        initial_chapter_title=branch_draft.get('chapter_title', ''),
        initial_chapter_number=initial_chapter_number
    )

@bp.route('/continue_story/<int:story_id>', methods=['POST'])
@login_required
def continue_story(story_id):
    try:
        story = Story.query.get_or_404(story_id)

        # Check if user can continue the story (author or collaborative)
        if not _can_continue_story(story, current_user):
            return jsonify({"error": "Μπορείτε να συνεχίσετε μόνο τις δικές σας ιστορίες ή συνεργατικές ιστορίες στις οποίες είστε συνεργάτης!", "success": False}), 403

        # Get style parameter from request (optional)
        style_key = request.form.get('style', None)
        num_options = int(request.form.get('num_options', 5))

        # Generate cache key
        cache_key = get_cache_key(story_id, style_key, 'branching')
        cached_response = response_cache.get(cache_key)
        if cached_response:
            return jsonify({
                "success": True,
                "options": json.loads(cached_response),
                "message": "Προτάσεις διακλαδώσεων AI ανακτήθηκαν από cache!"
            })

        # Create prompt using prompt manager
        prompt_text = prompt_manager.create_branching_prompt(story, style_key, num_options)

        try:
            # Prepare full prompt with improved system message
            system_message = (
                "Είσαι ένας έμπειρος και δημιουργικός συγγραφέας anime ιστοριών στα ελληνικά. "
                "Η δουλειά σου είναι να δημιουργήσεις συναρπαστικές και ποικίλες προτάσεις συνέχειας "
                "που διατηρούν τη συνέπεια με την υπάρχουσα ιστορία και προσφέρουν ενδιαφέρουσες κατευθύνσεις."
            )
            full_prompt = f"{system_message}\n\n{prompt_text}"

            from google import genai
            try:
                from backend.core.config import Config
                genai_client = genai.Client(api_key=Config.GEMINI_API_KEY)
            except ImportError:
                from core.config import Config
                genai_client = genai.Client(api_key=Config.GEMINI_API_KEY)

            response = genai_client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=full_prompt
            )

            from flask import current_app
            current_app.logger.debug(f"AI response: {response.text[:200]}")

            # Parse response text to extract options (assuming numbered list)
            content = response.text.strip()
        except Exception as e:
            return jsonify({"error": f"AI not available: {str(e)}", "success": False}), 500

        # More robust parsing using regex
        options = []
        # Split by numbered patterns like 1., 1), (1), etc.
        parts = re.split(r'\n\s*\d+[\.\)\s]', content)
        for part in parts:
            part = part.strip()
            if part and len(part) > 10:  # Minimum length to be valid option
                # Clean up any remaining numbering
                part = re.sub(r'^\d+[\.\)\s]*', '', part).strip()
                if part:
                    options.append(part)

        # If regex parsing fails, try line-by-line approach
        if not options:
            for line in content.split('\n'):
                line = line.strip()
                if line and (line[0].isdigit() or line.startswith('-') or line.startswith('*')):
                    # Remove numbering or bullet
                    option_text = re.sub(r'^[\d\*\-\+\•]+\.?\s*', '', line).strip()
                    if option_text and len(option_text) > 10:
                        options.append(option_text)

        # Final fallback
        if not options:
            options = [content]

        # Cache the response
        response_cache.set(cache_key, json.dumps(options), ttl_minutes=30)

        return jsonify({
            "success": True,
            "options": options,
            "message": "Προτάσεις διακλαδώσεων AI δημιουργήθηκαν!"
        })

    except Exception as e:
        return jsonify({
            "error": f"Σφάλμα κατά τη δημιουργία διακλαδώσεων: {str(e)}",
            "success": False
        }), 500

@bp.route('/choose_branch/<int:story_id>', methods=['POST'])
@login_required
def choose_branch(story_id):
    try:
        story = Story.query.get_or_404(story_id)

        # Check if user can continue the story (author or collaborative)
        if not _can_continue_story(story, current_user):
            return jsonify({"error": "Δεν μπορείτε να επιλέξετε διακλάδωση για αυτή την ιστορία!", "success": False}), 403

        selected_option = request.form.get('selected_option')
        if not selected_option:
            return jsonify({"error": "Καμία επιλογή δεν επιλέχθηκε", "success": False}), 400

        # Create new chapter instead of appending to story content
        chapter_number = len(story.chapters) + 1
        chapter_title = f"Διακλάδωση {chapter_number}"
        chapter_word_count = len(selected_option.split())

        new_chapter = StoryChapter(
            story_id=story.id,
            chapter_number=chapter_number,
            title=chapter_title,
            content=selected_option,
            word_count=chapter_word_count
        )
        db.session.add(new_chapter)

        # Update story word count and reading time
        story.total_words += chapter_word_count
        story.avg_reading_time = story.total_words / 200.0

        # Award XP for choosing branch
        current_user.xp += 20
        current_user.update_level()
        current_user.check_award_badges()

        # Notify author, collaborators, and followers (branch chapter; correct writer)
        notify_new_chapter(story, current_user, chapter_title)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Η διακλάδωση εφαρμόστηκε στην ιστορία!",
            "new_content": selected_option[-500:]  # Last 500 chars for preview
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "error": f"Σφάλμα κατά την επιλογή διακλάδωσης: {str(e)}",
            "success": False
        }), 500


# NOTE: favorite_story and unfavorite_story are handled by the social blueprint
# (returns JSON API). The redirect-based versions below are kept only for
# backwards compatibility with any direct form POST that doesn't use AJAX.

@bp.route('/story_stats/<int:story_id>')
@login_required
def story_stats(story_id):
    """Show detailed statistics for a story"""
    story = Story.query.get_or_404(story_id)

    # Check if user can view stats (author or collaborator)
    is_collaborator = current_user in story.collaborators.all() if story.is_collaborative else False
    if story.author.id != current_user.id and not is_collaborator:
        flash('Μπορείτε να δείτε στατιστικά μόνο για τις δικές σας ιστορίες!')
        return redirect(url_for('stories.story_detail', story_id=story_id))

    # Get chapter statistics
    chapters = StoryChapter.query.filter_by(story_id=story_id).order_by(StoryChapter.chapter_number).all()

    # Get rating distribution
    ratings = Rating.query.filter_by(story_id=story_id).all()
    rating_counts = {}
    for i in range(1, 11):
        rating_counts[i] = 0
    for rating in ratings:
        rating_counts[rating.rating] += 1

    # Get comment count
    comment_count = Comment.query.filter_by(story_id=story_id).count()

    # Get view statistics over time (simplified)
    views = StoryView.query.filter_by(story_id=story_id).count()

    unique_logged = (
        db.session.query(func.count(func.distinct(StoryView.user_id)))
        .filter(StoryView.story_id == story_id, StoryView.user_id.isnot(None))
        .scalar()
        or 0
    )
    anon_views = StoryView.query.filter(
        StoryView.story_id == story_id, StoryView.user_id.is_(None)
    ).count()
    unique_viewers = int(unique_logged) + (1 if anon_views else 0)

    avg_rating = float(story.rating or 0.0) if (story.rating_count or 0) > 0 else (
        sum(r.rating for r in ratings) / len(ratings) if ratings else 0.0
    )

    view_rows = StoryView.query.filter_by(story_id=story_id).all()
    times = [v.time_spent for v in view_rows if (v.time_spent or 0) > 0]
    avg_time = (sum(times) / len(times)) if times else 0.0

    top_rows = (
        db.session.query(User, func.count(Comment.id).label("cnt"))
        .join(Comment, User.id == Comment.user_id)
        .filter(Comment.story_id == story_id)
        .group_by(User.id)
        .order_by(func.count(Comment.id).desc())
        .limit(8)
        .all()
    )
    top_commenters = [
        SimpleNamespace(username=u.username, comment_count=int(cnt or 0))
        for u, cnt in top_rows
    ]

    return render_template('story_stats.html',
                         story=story,
                         chapters=chapters,
                         rating_counts=rating_counts,
                         comment_count=comment_count,
                         total_views=views,
                         unique_viewers=unique_viewers,
                         avg_rating=avg_rating,
                         avg_time=avg_time,
                         top_commenters=top_commenters)

@bp.route('/generate_full_story', methods=['POST'])
@login_required
def generate_full_story():
    """Generate a full story draft for chapter 1 from a short prompt."""
    try:
        data = request.get_json(silent=True) or {}
        prompt = (data.get('prompt') or '').strip()
        if not prompt:
            return jsonify({"error": "Παρακαλώ εισάγετε μια περιγραφή για την ιστορία", "success": False}), 400

        # Get user selections from session
        selections = session.get('story_selections', {})
        universe_id = selections.get('universe_id', '')
        universe = None
        if universe_id:
            try:
                universe_id_int = int(universe_id)
                universe = Universe.query.get(universe_id_int)
                if universe:
                    membership = UniverseMembership.query.filter_by(
                        universe_id=universe_id_int,
                        user_id=current_user.id
                    ).first()
            except (ValueError, TypeError):
                universe = None

        system_msg = (
            "Είσαι ένας έμπειρος και δημιουργικός συγγραφέας anime ιστοριών στα ελληνικά. "
            "Η δουλειά σου είναι να γράψεις ένα εξαιρετικά καλογραμμένο πρώτο κεφάλαιο (500-800 λέξεις) που:\n"
            "- Έχει ζωντανές και λεπτομερείς περιγραφές (τόπων, χαρακτήρων, συναισθημάτων)\n"
            "- Περιλαμβάνει φυσικούς και ενδιαφέροντες διαλόγους\n"
            "- Έχει καλή ροή και ρυθμό\n"
            "- Χτίζει ατμόσφαιρα και δημιουργεί αγκίστρι για το επόμενο κεφάλαιο\n"
            "- Χρησιμοποιεί anime-style γραφή με συναισθηματικό βάθος\n"
            "- Απόφυγε προλόγους, εργαλειακές φράσεις ή γενικότητες\n"
            "- Εστίασε σε συγκεκριμένες σκηνές και γεγονότα"
        )

        # Build user prompt with selections
        user_prompt_parts = [f"Θέμα/οδηγίες: {prompt}"]

        if selections.get('story_types'):
            user_prompt_parts.append(f"Τύποι Ιστορίας: {selections['story_types']}")
        if selections.get('characters'):
            user_prompt_parts.append(f"Βασικοί Χαρακτήρες: {selections['characters']}")
        if selections.get('tags'):
            user_prompt_parts.append(f"Tags/Genres: {selections['tags']}")
        if universe:
            user_prompt_parts.append(f"Σύμπαν: {universe.name}")
            if universe.lore:
                user_prompt_parts.append(f"Ιστορία Σύμπαντος: {universe.lore}")

        user_prompt_parts.append("\nΚεφάλαιο 1:")
        user_prompt = "\n".join(user_prompt_parts)

        try:
            from google import genai
            try:
                from backend.core.config import Config
                genai_client = genai.Client(api_key=Config.GEMINI_API_KEY)
            except ImportError:
                from core.config import Config
                genai_client = genai.Client(api_key=Config.GEMINI_API_KEY)

            full_prompt = f"{system_msg}\n\n{user_prompt}"
            response = genai_client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=full_prompt
            )

            story_text = response.text.strip()
        except Exception as e:
            return jsonify({"error": f"Σφάλμα AI: {str(e)}", "success": False}), 500

        return jsonify({"success": True, "story": story_text})
    except Exception as e:
        return jsonify({"error": f"Σφάλμα: {str(e)}", "success": False}), 500

@bp.route('/save_summary_to_session', methods=['POST'])
@login_required
def save_summary_to_session():
    """Save summary to session for use as context when writing chapters"""
    try:
        data = request.get_json()
        summary = data.get('summary', '').strip()
        if summary:
            if 'story_selections' not in session:
                session['story_selections'] = {}
            session['story_selections']['summary'] = summary
            session['current_summary'] = summary
            session.permanent = True
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@bp.route('/ai_suggestion', methods=['POST'])
@login_required
def ai_suggestion():
    """Provide AI suggestions for story writing using Google Generative AI"""
    try:
        data = request.get_json()
        current_text = data.get('text', '')
        suggestion_type = data.get('type', 'continue')  # 'continue', 'improve', 'expand'
        target = data.get('target', '')  # 'summary' or 'chapter_X_content'
        is_summary = (target == 'summary')
        previous_chapters = data.get('previous_chapters', [])  # List of previous chapters

        min_length = 5 if suggestion_type == 'spellcheck' else 10
        if not current_text or len(current_text.strip()) < min_length:
            return jsonify({"error": f"Το κείμενο πρέπει να είναι τουλάχιστον {min_length} χαρακτήρες", "success": False}), 400

        # Get user selections from session (from select_story_options)
        selections = session.get('story_selections', {})
        story_types = selections.get('story_types', '')
        characters = selections.get('characters', '')
        tags = selections.get('tags', '')
        universe_id = selections.get('universe_id', '')
        universe = None
        if universe_id:
            try:
                universe_id_int = int(universe_id)
                universe = Universe.query.get(universe_id_int)
                if universe:
                    membership = UniverseMembership.query.filter_by(
                        universe_id=universe_id_int,
                        user_id=current_user.id
                    ).first()
                    if not (
                        universe.is_public or
                        universe.creator_id == current_user.id or
                        membership
                    ):
                        universe = None
            except (ValueError, TypeError):
                universe = None

        # Create prompts based on suggestion type, incorporating story types
        # Use the improved prompt manager (already imported at top)
        
        # Build context from story if available
        context = {}
        story_id = data.get('story_id')  # Get story_id from request if provided
        if story_id:
            try:
                story = Story.query.get(story_id)
                if story:
                    context = prompt_manager.get_story_context(story)
            except:
                pass
        
        # Build selections dict with ALL selections from select_story_options
        selections_dict = {}
        if story_types:
            selections_dict['story_types'] = story_types
        if characters:
            selections_dict['characters'] = characters
        if tags:
            selections_dict['tags'] = tags
        if universe:
            selections_dict['universe'] = universe.name
            if universe.lore:
                selections_dict['universe_lore'] = universe.lore
        
        # Get summary from session if writing chapters (to use as context)
        summary_text = None
        if not is_summary:
            # Get summary from current form if available (user might have written it)
            if 'story_selections' in session:
                summary_text = session.get('story_selections', {}).get('summary', '')
            # Also try to get from a temporary summary storage
            if not summary_text:
                summary_text = session.get('current_summary', '')
        
        # Use the improved prompt manager method
        prompt_text = prompt_manager.create_suggestion_prompt(
            current_text, 
            suggestion_type, 
            context=context if context else None,
            selections=selections_dict if selections_dict else None,
            is_summary=is_summary,
            summary_context=summary_text if summary_text else None,
            previous_chapters=previous_chapters if previous_chapters else None
        )
        
        system_msg = """Είσαι ένας έμπειρος συγγραφέας και editor anime/manga ιστοριών με βαθιά κατανόηση όλων των anime genres και storytelling styles. 
Ειδικεύεσαι σε: Isekai, Action, Adventure, Comedy, Drama, Fantasy, Horror, Mystery, Romance, Sci-Fi, Slice of Life, Supernatural, Thriller.
Η δουλειά σου είναι να δημιουργείς immersive, συναισθηματικά πλούσιες και δυναμικές anime narratives στα ελληνικά, προσαρμοσμένες στο συγκεκριμένο genre/style της ιστορίας."""
        prompt = prompt_text

        try:
            # Κλήση στο Gemini API
            try:
                from backend.core.config import Config
                genai_client = genai.Client(api_key=Config.GEMINI_API_KEY)
            except ImportError:
                from core.config import Config
                genai_client = genai.Client(api_key=Config.GEMINI_API_KEY)
            
            full_prompt = f"{system_msg}\n\n{prompt}"
            response = genai_client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=full_prompt
            )

            # Το προτεινόμενο κείμενο
            suggestion = response.text.strip()
        except Exception as e:
            return jsonify({"error": f"AI not available: {str(e)}", "success": False}), 500

        return jsonify({
            "success": True,
            "suggestion": suggestion,
            "type": suggestion_type
        })

    except Exception as e:
        import traceback
        print(f"Error in ai_suggestion: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")

        # Προσαρμοσμένα μηνύματα σφαλμάτων
        if "authentication" in str(e).lower() or "api_key" in str(e).lower():
            error_msg = "Σφάλμα εξουσιοδότησης API. Ελέγξτε το GEMINI_API_KEY σας."
        elif "rate limit" in str(e).lower():
            error_msg = "Το όριο χρήσης του API έχει εξαντληθεί. Δοκιμάστε αργότερα."
        elif "network" in str(e).lower() or "connection" in str(e).lower():
            error_msg = "Σφάλμα δικτύου. Ελέγξτε τη σύνδεσή σας στο διαδίκτυο."
        else:
            error_msg = f"Σφάλμα κατά τη λήψη AI πρότασης: {str(e)}"

        return jsonify({"error": error_msg, "success": False}), 500
