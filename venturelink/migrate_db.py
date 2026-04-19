"""Run once to add new columns to existing database."""
from app import create_app, db

app = create_app()

with app.app_context():
    with db.engine.connect() as conn:
        # Add email_verified to user table
        try:
            conn.execute(db.text('ALTER TABLE user ADD COLUMN email_verified BOOLEAN'))
            print("Added: user.email_verified")
        except Exception as e:
            print(f"Skipped user.email_verified ({e})")

        # Add portfolio_images table (handled by db.create_all, but run anyway)
        try:
            db.create_all()
            print("Created any missing tables.")
        except Exception as e:
            print(f"create_all error: {e}")

        conn.commit()

print("Migration complete.")
