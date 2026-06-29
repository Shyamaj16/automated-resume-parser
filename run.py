import os
from app import create_app
from app.database import db

app = create_app()

# Auto-create tables for local SQLite fallback execution out-of-the-box
with app.app_context():
    if app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite'):
        db.create_all()
        # Verify if standard skills need to be pre-seeded (optional but helpful)
        from models import Skill
        if Skill.query.count() == 0:
            from parser.nlp_parser import SKILL_KEYWORDS
            for s in SKILL_KEYWORDS:
                # Capitalize nicely
                fmt = s.upper() if len(s) <= 3 or s in ['next.js', 'node.js', 'nuxt.js', 'nest.js', 'spring boot'] else s.title()
                db.session.add(Skill(skill_name=fmt))
            db.session.commit()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=True)
