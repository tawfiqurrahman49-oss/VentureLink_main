from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():
    user = User.query.filter_by(email='tawfiqurrahman49@gmail.com').first()
    if user:
        user.role = 'admin'
        db.session.commit()
        print(f'{user.email} is now an admin.')
    else:
        print('User not found.')