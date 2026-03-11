from app import app, db, User, Department
from werkzeug.security import generate_password_hash
import random

dummy_users = [
    ("budi", "Budi Santoso", "IT Support"),
    ("siti", "Siti Aminah", "Human Resources"),
    ("agus", "Agus Setiawan", "Finance"),
    ("dewi", "Dewi Lestari", "Operations"),
    ("bambang", "Bambang Pamungkas", "IT Support"),
    ("ani", "Ani Wijaya", "Human Resources"),
    ("eko", "Eko Prasetyo", "Finance"),
    ("ratna", "Ratna Sari", "Operations"),
    ("joko", "Joko Susanto", "IT Support"),
    ("maya", "Maya Indah", "Human Resources"),
    ("dedi", "Dedi Kusnadi", "Finance"),
    ("linda", "Linda Permata", "Operations"),
    ("hendra", "Hendra Gunawan", "IT Support"),
    ("rina", "Rina Marlina", "Human Resources"),
    ("wahyu", "Wahyu Hidayat", "Finance"),
    ("nita", "Nita Anggraeni", "Operations"),
    ("farhan", "Farhan Maulana", "IT Support"),
    ("yuni", "Yuni Rahayu", "Human Resources"),
    ("rizky", "Rizky Firmansyah", "Finance"),
    ("putri", "Putri Wulandari", "Operations"),
    ("irfan", "Irfan Hakim", "IT Support"),
    ("novi", "Novi Permatasari", "Human Resources"),
    ("arif", "Arif Rahman", "Finance"),
    ("diana", "Diana Puspita", "Operations"),
    ("taufik", "Taufik Kurniawan", "IT Support"),
]

def seed_users():
    with app.app_context():
        # Get departments
        departments = {d.name: d.id for d in Department.query.all()}
        
        if not departments:
            print("No departments found. Please run app.py first to create initial departments.")
            return

        for username, full_name, dept_name in dummy_users:
            if not User.query.filter_by(username=username).first():
                hashed_pw = generate_password_hash("password123", method='pbkdf2:sha256')
                dept_id = departments.get(dept_name)
                
                new_user = User(
                    username=username,
                    password=hashed_pw,
                    full_name=full_name,
                    department_id=dept_id,
                    role='user',
                    qr_code_data=f"USER_{username.upper()}"
                )
                db.session.add(new_user)
                print(f"Added user: {full_name} ({username})")
        
        db.session.commit()
        print("Successfully seeded dummy users!")

if __name__ == "__main__":
    seed_users()
