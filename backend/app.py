from flask import Flask, request, redirect, url_for
from flask_login import LoginManager, login_required
from flask_wtf.csrf import CSRFProtect
import logging
import os
from urllib.parse import parse_qs
from sqlalchemy import inspect, text
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
from google import genai

try:
    from backend.core.config import Config
    from backend.core.models import db
    from backend.core.notifications import notify_followers
    from backend.routes.auth import bp as auth_bp, load_user
    from backend.routes.stories import bp as stories_bp
    from backend.routes.social import bp as social_bp
    from backend.routes.universes import bp as universes_bp
    from backend.routes.users import bp as users_bp
    from backend.routes.search import bp as search_bp
    from backend.routes.notifications import bp as notifications_bp
    from backend.routes.stats import bp as stats_bp
    from backend.routes.static import bp as static_bp
    from backend.routes.main import bp as main_bp
    from backend.routes.presence import bp as presence_bp
    from backend.routes.core import bp as core_bp
except ImportError:
    from core.config import Config
    from core.models import db
    from core.notifications import notify_followers
    from routes.auth import bp as auth_bp, load_user
    from routes.stories import bp as stories_bp
    from routes.social import bp as social_bp
    from routes.universes import bp as universes_bp
    from routes.users import bp as users_bp
    from routes.search import bp as search_bp
    from routes.notifications import bp as notifications_bp
    from routes.stats import bp as stats_bp
    from routes.static import bp as static_bp
    from routes.main import bp as main_bp
    from routes.presence import bp as presence_bp
    from routes.core import bp as core_bp

# Φόρτωση .env από backend/ (ώστε να δουλεύει αν τρέχεις από ρίζα ή από backend/)
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_BACKEND_DIR, ".env"))
genai_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Project root (parent of backend/) for frontend paths
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)
_FRONTEND_TEMPLATES = os.path.join(_PROJECT_ROOT, "frontend", "templates")
_FRONTEND_STATIC = os.path.join(_PROJECT_ROOT, "frontend", "static")

app = Flask(
    __name__,
    template_folder=_FRONTEND_TEMPLATES,
    static_folder=_FRONTEND_STATIC,
)
app.config.from_object(Config)
csrf = CSRFProtect(app)
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(stories_bp)
app.register_blueprint(social_bp)
app.register_blueprint(universes_bp)
app.register_blueprint(users_bp)
app.register_blueprint(search_bp)
app.register_blueprint(notifications_bp)
app.register_blueprint(stats_bp)
app.register_blueprint(static_bp)
app.register_blueprint(main_bp)
app.register_blueprint(presence_bp)
app.register_blueprint(core_bp)

def _get_query_param_safe(key, default=''):
    raw_qs = request.query_string or b''
    if isinstance(raw_qs, bytes):
        raw_qs = raw_qs.decode('utf-8', errors='ignore')
    params = parse_qs(raw_qs, keep_blank_values=True, encoding='utf-8', errors='ignore')
    values = params.get(key)
    if not values:
        return default
    return values[0]


def ensure_notification_universe_column():
    """Add universe/requester columns to notifications table if missing."""
    inspector = inspect(db.engine)
    columns = {column['name'] for column in inspector.get_columns('notification')}
    with db.engine.begin() as connection:
        if 'related_universe_id' not in columns:
            connection.execute(text("ALTER TABLE notification ADD COLUMN related_universe_id INTEGER"))
        if 'requester_user_id' not in columns:
            connection.execute(text("ALTER TABLE notification ADD COLUMN requester_user_id INTEGER"))
        connection.execute(text(
            "UPDATE notification "
            "SET related_universe_id = related_story_id "
            "WHERE related_universe_id IS NULL "
            "AND type IN ('universe_join_request', 'universe_join_response') "
            "AND related_story_id IS NOT NULL"
        ))



# User loader is now in routes.auth
login_manager.user_loader(load_user)


# Configure logging (logs live in backend/logs)
_LOGS_DIR = os.path.join(_BACKEND_DIR, "logs")
os.makedirs(_LOGS_DIR, exist_ok=True)
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(_LOGS_DIR, "app.log"), encoding="utf-8"),
        logging.StreamHandler(),
    ],
)



# -----------------
# Routes
# -----------------

@app.route('/register', methods=['GET','POST'])
def register():
    return redirect(url_for('auth.register'))

@app.route('/login', methods=['GET','POST'])
def login():
    return redirect(url_for('auth.login'))

@app.route('/logout')
@login_required
def logout():
    return redirect(url_for('auth.logout'))

@app.route('/story/<int:story_id>/chapter/<int:chapter_number>')
def chapter_detail(story_id, chapter_number):
    return redirect(url_for('stories.chapter_detail', story_id=story_id, chapter_number=chapter_number))

@app.route('/story/<int:story_id>', methods=['GET'])
def story_detail(story_id):
    return redirect(url_for('stories.story_detail', story_id=story_id))

@app.route('/select_story_options', methods=['GET', 'POST'])
def select_story_options():
    return redirect(url_for('stories.select_story_options'))

@app.route('/new_story', methods=['GET', 'POST'])
def new_story():
    return redirect(url_for('stories.new_story', **request.args))


@app.route('/append_story/<int:story_id>', methods=['GET', 'POST'])
def append_story(story_id):
    return redirect(url_for('stories.append_story', story_id=story_id))






@app.route('/continue_story/<int:story_id>', methods=['POST'])
def continue_story(story_id):
    return redirect(url_for('stories.continue_story', story_id=story_id), code=307)

@app.route('/choose_branch/<int:story_id>', methods=['POST'])
def choose_branch(story_id):
    return redirect(url_for('stories.choose_branch', story_id=story_id), code=307)

@app.route('/save_summary_to_session', methods=['POST'])
def save_summary_to_session():
    return redirect(url_for('stories.save_summary_to_session'), code=307)

@app.route('/ai_suggestion', methods=['POST'])
def ai_suggestion():
    return redirect(url_for('stories.ai_suggestion'), code=307)

@app.route('/generate_full_story', methods=['POST'])
def generate_full_story():
    return redirect(url_for('stories.generate_full_story'), code=307)

@app.route('/story_stats/<int:story_id>')
def story_stats(story_id):
    return redirect(url_for('stories.story_stats', story_id=story_id))

if __name__ == '__main__':
    scheduler = BackgroundScheduler()
    scheduler.start()

    with app.app_context():
        db.create_all()
        ensure_notification_universe_column()

    try:
        # Bind to localhost and disable reloader to avoid intermittent resets during dev
        app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=False)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
