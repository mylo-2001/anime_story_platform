"""
Authentication Routes - Login, Register, Logout
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from urllib.parse import urlparse, urljoin
try:
    from backend.core.models import db, User
except ImportError:
    from core.models import db, User

bp = Blueprint('auth', __name__)

def _is_safe_url(target):
    """Validate that a redirect target stays on the same host (prevents open redirect)."""
    ref = urlparse(request.host_url)
    test = urlparse(urljoin(request.host_url, target))
    return test.scheme in ('http', 'https') and ref.netloc == test.netloc

@bp.route('/register', methods=['GET','POST'])
def register():
    # Ensure session is permanent for CSRF token validation
    session.permanent = True
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        # Validation
        if not username or not password:
            flash("Παρακαλώ συμπληρώστε όλα τα πεδία.", 'error')
            return render_template('register.html')

        if len(username) < 3:
            flash("Το όνομα χρήστη πρέπει να έχει τουλάχιστον 3 χαρακτήρες.", 'error')
            return render_template('register.html')

        if len(password) < 6:
            flash("Ο κωδικός πρέπει να έχει τουλάχιστον 6 χαρακτήρες.", 'error')
            return render_template('register.html')

        if User.query.filter_by(username=username).first():
            flash("Το όνομα χρήστη υπάρχει ήδη. Παρακαλώ επιλέξτε άλλο.", 'error')
            return render_template('register.html')

        try:
            new_user = User(username=username, password=generate_password_hash(password))
            db.session.add(new_user)
            db.session.commit()
            flash("Εγγραφή επιτυχής! Παρακαλώ συνδεθείτε.", 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            from flask import current_app
            current_app.logger.error(f"Error during registration: {str(e)}")
            flash("Σφάλμα κατά την εγγραφή. Παρακαλώ δοκιμάστε ξανά.", 'error')
            return render_template('register.html')

    return render_template('register.html')

@bp.route('/login', methods=['GET','POST'])
def login():
    # Ensure session is permanent for CSRF token validation
    session.permanent = True
    if request.method == 'GET':
        from flask import current_app
        current_app.logger.info(
            "login page opened: host=%s path=%s session_keys=%s authenticated=%s",
            request.host,
            request.path,
            list(session.keys()),
            request.current_user.is_authenticated if hasattr(request, 'current_user') else False,
        )
    if request.method == 'POST':
        # Check if CSRF token exists
        csrf_token = request.form.get('csrf_token')
        if not csrf_token:
            from flask import current_app
            current_app.logger.warning('CSRF token missing in login form')
            flash('Το αίτημά σας έχει λήξει. Παρακαλώ ανανεώστε τη σελίδα και δοκιμάστε ξανά.', 'error')
            return render_template('login.html')

        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash("Παρακαλώ συμπληρώστε όλα τα πεδία.", 'error')
            return render_template('login.html')

        user = User.query.filter_by(username=username).first()
        if user:
            # Check if password is hashed
            if check_password_hash(user.password, password):
                login_user(user, remember=True)
                from flask import current_app
                current_app.logger.info(
                    "login success: username=%s user_id=%s host=%s session_keys=%s",
                    user.username,
                    user.id,
                    request.host,
                    list(session.keys()),
                )
                flash("Συνδεθήκατε επιτυχώς!", 'success')
                next_page = request.args.get('next')
                if next_page and _is_safe_url(next_page):
                    return redirect(next_page)
                return redirect(url_for('main.index'))
            # Backward compatibility: check plain text and hash if matches
            elif user.password == password:
                user.password = generate_password_hash(password)
                db.session.commit()
                login_user(user, remember=True)
                from flask import current_app
                current_app.logger.info(
                    "login success (legacy password): username=%s user_id=%s host=%s session_keys=%s",
                    user.username,
                    user.id,
                    request.host,
                    list(session.keys()),
                )
                flash("Συνδεθήκατε επιτυχώς!", 'success')
                next_page = request.args.get('next')
                if next_page and _is_safe_url(next_page):
                    return redirect(next_page)
                return redirect(url_for('main.index'))
        from flask import current_app
        current_app.logger.warning(
            "login failed: username=%s host=%s session_keys=%s",
            username,
            request.host,
            list(session.keys()),
        )
        flash("Λάθος όνομα χρήστη ή κωδικός!", 'error')
    return render_template('login.html')

@bp.route('/logout')
@login_required
def logout():
    from flask import current_app
    current_app.logger.info(
        "logout: username=%s user_id=%s host=%s session_keys_before=%s",
        getattr(request, 'current_user', None).username if hasattr(request, 'current_user') and request.current_user else 'unknown',
        getattr(getattr(request, 'current_user', None), 'id', None) if hasattr(request, 'current_user') and request.current_user else None,
        request.host,
        list(session.keys()),
    )
    logout_user()
    return redirect(url_for('main.index'))

def load_user(user_id):
    try:
        user = User.query.get(int(user_id))
        from flask import current_app
        current_app.logger.info(
            "load_user: user_id=%s found=%s path=%s host=%s",
            user_id,
            bool(user),
            request.path if request else "n/a",
            request.host if request else "n/a",
        )
        return user
    except Exception:
        from flask import current_app
        current_app.logger.exception("load_user failed for user_id=%s", user_id)
        return None
