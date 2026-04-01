# Anime Story Platform

Anime Story Platform is a Flask-based web application for creating and reading anime-inspired stories with AI-assisted writing, collaborative storytelling, universes, and social interactions.

This project is my undergraduate thesis project for **Ionian University**.

## Features

- AI-assisted writing for summaries and chapters
- Story creation with selectable options (types, characters, tags, universe)
- Collaborative stories with invitations
- Universe system (public/private) with join requests and notifications
- User profiles, likes, ratings, comments, and favorites
- Search, statistics, and activity notifications

## UI Preview

The platform includes a complete anime-themed interface for discovery, writing, collaboration, and profile management.

<p>
  <img src="docs/screenshots/01-home-dark.png" alt="Home page (dark theme)" width="280"/>
  <img src="docs/screenshots/04-login.png" alt="Login page" width="280"/>
  <img src="docs/screenshots/06-feed-dark.png" alt="Feed page (dark theme)" width="280"/>
</p>
<p>
  <img src="docs/screenshots/08-create-story-1.png" alt="Story creation editor" width="280"/>
  <img src="docs/screenshots/10-create-universe.png" alt="Universe creation form" width="280"/>
  <img src="docs/screenshots/11-profile-dark.png" alt="User profile page" width="280"/>
</p>

Additional screenshots are available in `docs/screenshots/`.

## Tech Stack

- **Backend:** Python, Flask, SQLAlchemy, Flask-Login, Flask-WTF
- **Frontend:** Jinja2 templates, HTML/CSS/JavaScript
- **Database:** SQLite (development)
- **AI Integration:** Google Gemini API

## Project Structure

```text
anime_story_platform/
|- backend/
|  |- core/                # config, models, business logic
|  |- routes/              # Flask blueprints/endpoints
|  |- requirements/        # Python dependencies
|  |- logs/                # runtime logs (gitignored)
|  |- .env.example         # environment template
|  |- app.py               # main Flask app
|  \- __main__.py          # module entrypoint
|- frontend/
|  |- templates/           # Jinja2 HTML templates
|  \- static/              # CSS/JS/assets
|- tests/                  # automated tests
|- backups/                # local DB backups (gitignored)
|- docker-compose.yml
|- Dockerfile
\- README.md
```

### High-Level Architecture

```mermaid
flowchart LR
  U[User Browser] --> F[Flask App - backend/app.py]
  F --> R[Routes - backend/routes]
  R --> C[Core Logic - backend/core]
  C --> D[(SQLite DB)]
  R --> T[Templates - frontend/templates]
  T --> U
```

## Requirements

- Python 3.10+ recommended
- `pip`
- A valid `GEMINI_API_KEY`

## Local Setup

1. Clone the repository and open the project root.
2. Create a virtual environment:
   - **Windows (PowerShell):** `python -m venv venv && .\venv\Scripts\Activate`
   - **macOS/Linux:** `python -m venv venv && source venv/bin/activate`
3. Install dependencies:
   - `pip install -r backend/requirements/requirements.txt`
4. Create environment file:
   - Copy `backend/.env.example` to `backend/.env`
   - Fill in your values:
     - `SECRET_KEY`
     - `GEMINI_API_KEY`

## Run the Application

From the project root:

- `python -m backend.app`

The app runs at:

- `http://127.0.0.1:5000`

## Docker (Optional)

1. Ensure `backend/.env` exists with valid keys.
2. Run:
   - `docker-compose up --build`
3. Open:
   - `http://localhost:5000`

## Testing

Run tests from the project root:

- `pytest tests/`

## Security Notes

- Keep `backend/.env` private and never commit it
- Use strong values for `SECRET_KEY`
- Rotate API keys if they are ever exposed

## Backup

For Unix-like systems, you can run:

- `bash backup_db.sh`

It creates timestamped SQLite backups in `backups/`.

## License

This project is licensed under the terms in `LICENSE`.
