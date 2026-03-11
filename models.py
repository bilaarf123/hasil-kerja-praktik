from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    users = db.relationship('User', backref='department', lazy=True)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    phone_number = db.Column(db.String(20), nullable=True)
    birth_date = db.Column(db.String(20), nullable=True)
    address = db.Column(db.String(200), nullable=True)
    position = db.Column(db.String(100), nullable=True)
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=True)
    role = db.Column(db.String(50), default='user') # 'admin' or 'user'
    
    # New fields
    rank = db.Column(db.String(100), nullable=True)
    nrp = db.Column(db.String(50), nullable=True)
    
    # For QR Code generation (unique identifier)
    qr_code_data = db.Column(db.String(200), unique=True, nullable=True)

class Asset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Kode Lokasi (12 Digit Komponen)
    yayasan = db.Column(db.String(4), nullable=True)
    rektorat = db.Column(db.String(2), nullable=True)
    fakultas = db.Column(db.String(2), nullable=True)
    prodi = db.Column(db.String(50), nullable=True)
    ruangan = db.Column(db.String(2), nullable=True)
    
    # Kode Barang (15 Digit Komponen)
    golongan = db.Column(db.String(2), nullable=True)
    bidang = db.Column(db.String(2), nullable=True)
    kelompok = db.Column(db.String(2), nullable=True)
    sub_kel = db.Column(db.String(2), nullable=True)
    tahun = db.Column(db.String(4), nullable=True)
    urutan_ruangan = db.Column(db.String(50), nullable=True)
    nomor_urut = db.Column(db.String(2), nullable=True)
    
    # Info Umum
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100), nullable=True)
    location_desc = db.Column(db.String(150), nullable=True)
    description = db.Column(db.Text, nullable=True)
    condition = db.Column(db.String(50), default='Baik')
    
    # QR Code Data
    qr_data = db.Column(db.String(250), unique=True, nullable=True)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, default=datetime.now().date)
    arrival_time = db.Column(db.DateTime, nullable=True)
    departure_time = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(50), default='Absent') # Present, Late, etc.
    
    user = db.relationship('User', backref='attendance_records')
