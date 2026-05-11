import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_required, current_user
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
try:
    from backend.core.models import db, User
except ImportError:
    from core.models import db, User

bp = Blueprint('users', __name__)

def _normalize_profile_url(value, default_domain=None):
    value = (value or '').strip()
    if not value:
        return ''

    if default_domain and value.startswith('@'):
        value = value[1:]

    if default_domain and '/' not in value and '.' not in value:
        return f'https://{default_domain}/{value}'

    if value.startswith('//'):
        return f'https:{value}'

    if not value.startswith(('http://', 'https://')):
        return f'https://{value}'

    return value

@bp.route('/profile/<username>')
@login_required
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()

    # Build favorites and universes lists for profile columns
    try:
        favorites = []
        # favorite_stories is a dynamic relationship; call .all() safely
        if hasattr(user, 'favorite_stories'):
            try:
                favorites = list(user.favorite_stories.all())
            except Exception:
                # Fallback to iterating if .all() not available
                favorites = list(user.favorite_stories)

        # Universes created vs. member
        created_universes = list(getattr(user, 'universes', []) or [])
        member_universes = []
        if hasattr(user, 'universe_memberships') and user.universe_memberships:
            for m in user.universe_memberships:
                if getattr(m, 'universe', None) is not None:
                    member_universes.append(m.universe)

        # Merge without duplicates, prefer Creator role when applicable
        seen = set()
        all_universes = []
        # First add created with role label
        for u in created_universes:
            if u and u.id not in seen:
                seen.add(u.id)
                all_universes.append({"universe": u, "role": "Δημιουργός"})
        # Then add member-only
        for u in member_universes:
            if u and u.id not in seen:
                seen.add(u.id)
                all_universes.append({"universe": u, "role": "Μέλος"})
    except Exception:
        favorites = []
        all_universes = []

    return render_template('profile.html', user=user, favorite_stories=favorites, all_universes=all_universes)

@bp.route('/my_story_stats')
@login_required
def my_story_stats():
    """Show user's stories with links to their statistics"""
    stories = current_user.stories
    return render_template('my_story_stats.html', stories=stories)

@bp.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        bio = request.form.get('bio', '').strip()
        email_raw = request.form.get('email', '').strip()
        email_for_db = email_raw.lower() if email_raw else None

        if email_for_db:
            conflict = User.query.filter(
                User.id != current_user.id,
                func.lower(User.email) == email_for_db,
            ).first()
            if conflict:
                flash('Το email χρησιμοποιείται ήδη από άλλο λογαριασμό. Επιλέξτε διαφορετικό ή αφήστε το κενό.')
                return redirect(url_for('users.edit_profile'))

        current_user.bio = bio
        current_user.email = email_for_db
        current_user.instagram_link = _normalize_profile_url(request.form.get('instagram_link'), 'instagram.com')
        current_user.twitter_link = _normalize_profile_url(request.form.get('twitter_link'), 'x.com')
        current_user.website = _normalize_profile_url(request.form.get('website'))

        # Handle profile picture upload
        if 'profile_picture' in request.files:
            file = request.files['profile_picture']
            if file.filename != '':
                from werkzeug.utils import secure_filename
                from PIL import Image

                filename = secure_filename(file.filename)
                if filename != '':
                    # Validate file size (max 5MB) - check before saving
                    file.seek(0, os.SEEK_END)
                    file_size = file.tell()
                    file.seek(0)  # Reset file pointer
                    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
                    if file_size > MAX_FILE_SIZE:
                        flash('Το αρχείο είναι πολύ μεγάλο. Μέγιστο μέγεθος: 5MB.')
                        return redirect(url_for('users.edit_profile'))
                    
                    # Create directory if it doesn't exist
                    # Note: We use relative path from the app root
                    # Or we should put it where app.static_folder is, but let's assume 'frontend/static/profile_pics' based on setup
                    # App static is configured as frontend/static in app.py
                    upload_folder = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'frontend', 'static', 'profile_pics')
                    os.makedirs(upload_folder, exist_ok=True)

                    # Validate file type
                    allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
                    if '.' not in filename or filename.rsplit('.', 1)[1].lower() not in allowed_extensions:
                        flash('Μη έγκυρος τύπος αρχείου. Επιτρέπονται μόνο PNG, JPG, JPEG, GIF.')
                        return redirect(url_for('users.edit_profile'))

                    # Generate unique filename
                    unique_filename = f"{uuid.uuid4().hex}_{filename}"
                    filepath = os.path.join(upload_folder, unique_filename)

                    try:
                        # Save and validate image
                        file.save(filepath)

                        # Open and validate image
                        with Image.open(filepath) as img:
                            img.verify()  # Verify it's a valid image

                        # Resize if too large (max 500x500)
                        with Image.open(filepath) as img:
                            if img.width > 500 or img.height > 500:
                                img.thumbnail((500, 500), Image.Resampling.LANCZOS)
                                img.save(filepath)

                        current_user.profile_picture = f'profile_pics/{unique_filename}'

                    except Exception as e:
                        # Remove invalid file
                        if os.path.exists(filepath):
                            os.remove(filepath)
                        flash('Σφάλμα κατά την αποθήκευση της εικόνας. Παρακαλώ δοκιμάστε ξανά.')
                        return redirect(url_for('users.edit_profile'))

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash('Αποτυχία αποθήκευσης: το email (ή άλλο πεδίο) υπάρχει ήδη στο σύστημα.')
            return redirect(url_for('users.edit_profile'))

        flash('Το προφίλ ενημερώθηκε επιτυχώς!')
        return redirect(url_for('users.profile', username=current_user.username))

    return render_template('edit_profile.html', user=current_user)

@bp.route('/toggle_theme', methods=['POST'])
def toggle_theme():
    # Make session permanent to persist across requests
    session.permanent = True
    # Read theme from request body if available, otherwise toggle from session
    data = request.get_json() or {}
    new_theme = data.get('theme')
    
    if new_theme and new_theme in ['dark', 'light']:
        # Use theme from client (localStorage)
        session['theme'] = new_theme
    else:
        # Fallback: toggle from session
        current = session.get('theme', 'light')
        new_theme = 'dark' if current == 'light' else 'light'
        session['theme'] = new_theme
    
    return jsonify({'success': True, 'theme': new_theme})
