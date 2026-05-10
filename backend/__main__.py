"""Entry point for: python -m backend.app (run from project root)."""
from apscheduler.schedulers.background import BackgroundScheduler

try:
    from backend.app import app, ensure_notification_universe_column
    from backend.core.models import db
except ImportError:
    from app import app, ensure_notification_universe_column
    from core.models import db

if __name__ == "__main__":
    scheduler = BackgroundScheduler()
    scheduler.start()
    with app.app_context():
        db.create_all()
        ensure_notification_universe_column()
    try:
        app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
