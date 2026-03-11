from models import db, User
from app import app

with app.app_context():
    u = User.query.filter_by(username='budi').first()
    if u:
        u.full_name = 'Denny Fourtjahjanto'
        u.qr_code_data = 'USER_DENNY'
        db.session.commit()
        print('Successfully updated budi to Denny Fourtjahjanto (QR: USER_DENNY)')
    else:
        print('User budi not found')
