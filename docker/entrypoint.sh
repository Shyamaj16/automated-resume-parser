#!/bin/sh

# Exit immediately if any command fails
set -e

# If PostgreSQL config is defined, wait for database readiness
if [ -n "$POSTGRES_HOST" ]; then
    echo "Waiting for PostgreSQL at $POSTGRES_HOST:${POSTGRES_PORT:-5432}..."
    while ! nc -z "$POSTGRES_HOST" "${POSTGRES_PORT:-5432}"; do
      sleep 0.5
    done
    echo "PostgreSQL database is ready!"
fi

# Run Database Migrations
echo "Configuring database schema..."
if [ ! -d "migrations" ]; then
    flask db init
fi

# Generate migration if needed and execute upgrade
flask db migrate -m "Docker auto migration" || echo "Migration generation skipped or already exist."
flask db upgrade || echo "Migrations already up to date."

# Seed standard skills if database is completely fresh
python -c "
from app import create_app
from app.database import db
from models import Skill
app = create_app()
with app.app_context():
    if Skill.query.count() == 0:
        from parser.nlp_parser import SKILL_KEYWORDS
        for s in SKILL_KEYWORDS:
            fmt = s.upper() if len(s) <= 3 or s in ['next.js', 'node.js', 'nuxt.js', 'nest.js', 'spring boot'] else s.title()
            db.session.add(Skill(skill_name=fmt))
        db.session.commit()
        print('Pre-seeded skills successfully!')
" || echo "Seeding completed or bypassed."

# Start services based on Container Role
if [ "$RUN_ROLE" = "worker" ]; then
    echo "Starting Celery worker container role..."
    exec celery -A app.celery_app worker --loglevel=info
else
    echo "Starting Flask web server container role..."
    exec gunicorn --bind 0.0.0.0:5000 "run:app"
fi
