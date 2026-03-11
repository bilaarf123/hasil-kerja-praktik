import os
import io
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, send_file
from sqlalchemy import extract
import qrcode
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Department, Attendance, Asset
from datetime import datetime, date

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here' # Change this in production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@app.context_processor
def inject_datetime():
    return {'datetime': datetime}

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
@login_required
def index():
    return redirect(url_for('dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau kata sandi salah', 'error')
            
    return render_template('auth/login.html')
    
@app.route('/api/login/qr', methods=['POST'])
def login_qr():
    data = request.get_json()
    qr_code = data.get('qr_code')
    
    if not qr_code:
        return jsonify({'status': 'error', 'message': 'Data QR Code tidak ditemukan.'}), 400
        
    user = User.query.filter_by(qr_code_data=qr_code).first()
    
    if user:
        login_user(user)
        return jsonify({'status': 'success', 'message': f'Selamat datang, {user.full_name}!'})
    else:
        return jsonify({'status': 'error', 'message': 'QR Code tidak dikenali atau tidak terdaftar.'}), 401

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    today = date.today()
    total_hadir = 0
    tepat_waktu = 0
    all_records = []

    if current_user.role == 'admin':
        # Admin melihat 15 aktivitas terbaru dari semua orang
        all_records = Attendance.query.order_by(Attendance.date.desc(), Attendance.arrival_time.desc()).limit(15).all()
        
        # Hitung statistik HARI INI untuk seluruh karyawan
        today_records = Attendance.query.filter_by(date=today).all()
        total_hadir = len([r for r in today_records if r.arrival_time is not None])
        
        # Asumsikan tepat waktu adalah sebelum jam 08:00 pagi
        tepat_waktu = len([r for r in today_records if r.arrival_time and r.arrival_time.hour < 8])
    else:
        # Jika user biasa, hitung dari record miliknya
        all_records = Attendance.query.filter_by(user_id=current_user.id).order_by(Attendance.date.desc(), Attendance.arrival_time.desc()).limit(10).all()
        total_hadir = len(current_user.attendance_records)
        tepat_waktu = len([r for r in current_user.attendance_records if r.arrival_time and r.arrival_time.hour < 8])
        
    return render_template('dashboard.html', 
                           user=current_user, 
                           all_records=all_records, 
                           total_hadir=total_hadir, 
                           tepat_waktu=tepat_waktu)

@app.route('/scan/arrival')
@login_required
def scan_arrival():
    # Mengambil filter dari query params (hanya untuk riwayat di bawah scanner)
    selected_day = request.args.get('day', type=int)
    selected_month = request.args.get('month', type=int)
    selected_year = request.args.get('year', type=int)
    
    query = Attendance.query.join(User)
    
    # Jika admin, bisa melihat semua. Jika user, hanya miliknya.
    if current_user.role != 'admin':
        query = query.filter(Attendance.user_id == current_user.id)
        
    if selected_day:
        query = query.filter(extract('day', Attendance.date) == selected_day)
    if selected_month:
        query = query.filter(extract('month', Attendance.date) == selected_month)
    if selected_year:
        query = query.filter(extract('year', Attendance.date) == selected_year)
    
    records = query.order_by(Attendance.date.desc(), Attendance.arrival_time.desc()).all()
    
    # Data untuk dropdown filter
    months = [
        (1, 'Januari'), (2, 'Februari'), (3, 'Maret'), (4, 'April'),
        (5, 'Mei'), (6, 'Juni'), (7, 'Juli'), (8, 'Agustus'),
        (9, 'September'), (10, 'Oktober'), (11, 'November'), (12, 'Desember')
    ]
    days = range(1, 32)
    current_year = datetime.now().year
    years = range(current_year - 4, current_year + 1)
    
    return render_template('scan.html', 
                           mode='arrival', 
                           user=current_user,
                           records=records,
                           days=days,
                           months=months,
                           years=years,
                           selected_day=selected_day,
                           selected_month=selected_month,
                           selected_year=selected_year)

@app.route('/scan/departure')
@login_required
def scan_departure():
    # Mengambil filter dari query params
    selected_day = request.args.get('day', type=int)
    selected_month = request.args.get('month', type=int)
    selected_year = request.args.get('year', type=int)
    
    query = Attendance.query.join(User).filter(Attendance.departure_time.isnot(None))
    
    # Jika admin, bisa melihat semua. Jika user, hanya miliknya.
    if current_user.role != 'admin':
        query = query.filter(Attendance.user_id == current_user.id)
        
    if selected_day:
        query = query.filter(extract('day', Attendance.date) == selected_day)
    if selected_month:
        query = query.filter(extract('month', Attendance.date) == selected_month)
    if selected_year:
        query = query.filter(extract('year', Attendance.date) == selected_year)
    
    records = query.order_by(Attendance.date.desc(), Attendance.departure_time.desc()).all()
    
    # Data untuk dropdown filter
    months = [
        (1, 'Januari'), (2, 'Februari'), (3, 'Maret'), (4, 'April'),
        (5, 'Mei'), (6, 'Juni'), (7, 'Juli'), (8, 'Agustus'),
        (9, 'September'), (10, 'Oktober'), (11, 'November'), (12, 'Desember')
    ]
    days = range(1, 32)
    current_year = datetime.now().year
    years = range(current_year - 4, current_year + 1)
    
    return render_template('scan.html', 
                           mode='departure', 
                           user=current_user,
                           records=records,
                           days=days,
                           months=months,
                           years=years,
                           selected_day=selected_day,
                           selected_month=selected_month,
                           selected_year=selected_year)

@app.route('/reports')
@login_required
def reports():
    # Mengambil filter dari query params
    selected_day = request.args.get('day', type=int)
    selected_month = request.args.get('month', type=int)
    selected_year = request.args.get('year', type=int)
    
    query = Attendance.query.join(User)
    
    # Filter Admin
    if current_user.role != 'admin':
        query = query.filter(Attendance.user_id == current_user.id)
        
    if selected_day:
        query = query.filter(extract('day', Attendance.date) == selected_day)
    if selected_month:
        query = query.filter(extract('month', Attendance.date) == selected_month)
    if selected_year:
        query = query.filter(extract('year', Attendance.date) == selected_year)
    
    records = query.order_by(Attendance.date.desc(), Attendance.arrival_time.desc()).all()
    
    # Data dropdown
    months = [
        (1, 'Januari'), (2, 'Februari'), (3, 'Maret'), (4, 'April'),
        (5, 'Mei'), (6, 'Juni'), (7, 'Juli'), (8, 'Agustus'),
        (9, 'September'), (10, 'Oktober'), (11, 'November'), (12, 'Desember')
    ]
    days = range(1, 32)
    current_year = datetime.now().year
    years = range(current_year - 4, current_year + 1)
    
    return render_template('reports.html', 
                           user=current_user,
                           records=records,
                           days=days,
                           months=months,
                           years=years,
                           selected_day=selected_day,
                           selected_month=selected_month,
                           selected_year=selected_year)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        password = request.form.get('password')
        
        current_user.full_name = full_name
        
        if password:
            current_user.password = generate_password_hash(password, method='pbkdf2:sha256')
            
        db.session.commit()
        flash('Profil berhasil diperbarui!', 'success')
        return redirect(url_for('profile'))
        
    return render_template('profile.html', user=current_user)

@app.route('/departments')
@login_required
def departments():
    # Menampilkan semua data karyawan secara terpadu
    users = User.query.all()
    return render_template('departments.html', users=users)

@app.route('/user/qr/<int:user_id>')
@login_required
def user_qr(user_id):
    user = User.query.get_or_404(user_id)
    qr_data = user.qr_code_data or f"USER_{user.username.upper()}"
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    return send_file(img_io, mimetype='image/png')

@app.route('/user/detail/<int:user_id>')
@login_required
def user_detail(user_id):
    user = User.query.get_or_404(user_id)
    return render_template('user_detail.html', user=user)

@app.route('/user/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
def user_edit(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone_number = request.form.get('phone_number')
        birth_date = request.form.get('birth_date')
        address = request.form.get('address')
        position = request.form.get('position')
        department_id = request.form.get('department_id')
        rank = request.form.get('rank')
        nrp = request.form.get('nrp')
        
        user.full_name = full_name
        user.phone_number = phone_number
        user.birth_date = birth_date
        user.address = address
        user.position = position
        user.department_id = department_id if department_id else None
        user.rank = rank
        user.nrp = nrp
            
        db.session.commit()
        flash('Data karyawan berhasil diperbarui!', 'success')
        return redirect(url_for('departments'))
        
    departments = Department.query.all()
    return render_template('user_edit.html', user=user, departments=departments)

@app.route('/user/delete/<int:user_id>')
@login_required
def user_delete(user_id):
    if current_user.role != 'admin':
        flash('Anda tidak memiliki akses untuk menghapus data.', 'error')
        return redirect(url_for('departments'))
        
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash(f'Karyawan {user.full_name} berhasil dihapus!', 'success')
    return redirect(url_for('departments'))

@app.route('/asset/add', methods=['GET', 'POST'])
@login_required
def add_asset():
    if request.method == 'POST':
        # Komponen Kode Lokasi
        yayasan = request.form.get('yayasan')
        rektorat = request.form.get('rektorat')
        fakultas = request.form.get('fakultas')
        prodi = request.form.get('prodi')
        ruangan = request.form.get('ruangan')
        
        # Komponen Kode Barang
        golongan = request.form.get('golongan')
        bidang = request.form.get('bidang')
        kelompok = request.form.get('kelompok')
        sub_kel = request.form.get('sub_kel')
        tahun = request.form.get('tahun')
        urutan_ruangan = request.form.get('urutan_ruangan')
        nomor_urut = request.form.get('nomor_urut')
        
        # Detail Aset
        name = request.form.get('nama_aset')
        category = request.form.get('kategori')
        location_desc = request.form.get('lokasi')
        description = request.form.get('deskripsi')
        condition = request.form.get('kondisi')
        
        # Generate Kode Gabungan untuk QR
        kode_gabungan = f"{yayasan} {rektorat} {fakultas} {prodi} {ruangan} {golongan} {bidang} {kelompok} {sub_kel} {tahun} {nomor_urut}"
        
        new_asset = Asset(
            yayasan=yayasan, rektorat=rektorat, fakultas=fakultas, prodi=prodi, ruangan=ruangan,
            golongan=golongan, bidang=bidang, kelompok=kelompok, sub_kel=sub_kel,
            tahun=tahun, urutan_ruangan=urutan_ruangan, nomor_urut=nomor_urut,
            name=name, category=category, location_desc=location_desc,
            description=description, condition=condition,
            qr_data=kode_gabungan
        )
        db.session.add(new_asset)
        db.session.commit()
        flash('Aset berhasil ditambahkan!', 'success')
        return redirect(url_for('departments'))
        
    return render_template('add_asset.html')

# Valid QR Codes
# VALID_OFFICE_CODES = ['OFFICE_123']

@app.route('/api/attendance/record', methods=['POST'])
@login_required
def record_attendance():
    data = request.get_json()
    qr_code = data.get('qr_code')
    scan_type = data.get('type') # 'arrival' or 'departure'
    
    # Validasi QR Code dihapus sesuai permintaan (Hapus Fitur QR Code Kantor)
    # if qr_code not in VALID_OFFICE_CODES:
    #     return jsonify({'status': 'error', 'message': 'Lokasi QR Code tidak valid.'}), 400
        
    today = date.today()
    record = Attendance.query.filter_by(user_id=current_user.id, date=today).first()
    
    if scan_type == 'arrival':
        if record and record.arrival_time:
             return jsonify({'status': 'error', 'message': 'Anda sudah melakukan absen masuk hari ini.'}), 400
             
        if not record:
            record = Attendance(user_id=current_user.id, date=today, arrival_time=datetime.now(), status='Present')
            db.session.add(record)
        else:
            record.arrival_time = datetime.now()
            
        db.session.commit()
        return jsonify({'status': 'success', 'message': 'Absen masuk berhasil!'})
        
    elif scan_type == 'departure':
        if not record or not record.arrival_time:
             return jsonify({'status': 'error', 'message': 'Anda harus melakukan absen masuk terlebih dahulu.'}), 400
             
        record.departure_time = datetime.now()
        db.session.commit()
        return jsonify({'status': 'success', 'message': 'Absen pulang berhasil!'})
        
    return jsonify({'status': 'error', 'message': 'Tipe pemindaian tidak valid.'}), 400

# Route office_qr dihapus sesuai permintaan

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create a test admin user if not exists
        if not User.query.filter_by(username='admin').first():
            hashed_pw = generate_password_hash('admin123', method='pbkdf2:sha256')
            admin = User(username='admin', password=hashed_pw, full_name='Administrator', role='admin')
            db.session.add(admin)
            
            # Add initial departments
            depts = ['IT Support', 'Human Resources', 'Finance', 'Operations']
            for d_name in depts:
                db.session.add(Department(name=d_name))
            db.session.commit() # Commit departments first to get IDs

            # Add dummy users
            dummy_users = [
                ("budi", "Denny Fourtjahjanto", "IT Support", "081234567890", "1990-05-15", "Jl. Merdeka No. 1", "Staff IT"),
                ("siti", "Siti Aminah", "Human Resources", "081234567891", "1992-08-20", "Jl. Mawar No. 5", "HR Specialist"),
                ("agus", "Agus Setiawan", "Finance", "081234567892", "1988-12-10", "Jl. Melati No. 12", "Accountant"),
                ("dewi", "Dewi Lestari", "Operations", "081234567893", "1995-03-25", "Jl. Anggrek No. 8", "Ops Coordinator"),
                ("bambang", "Bambang Pamungkas", "IT Support", "081234567894", "1985-07-30", "Jl. Garuda No. 3", "Senior Developer"),
                ("ani", "Ani Wijaya", "Human Resources", "081234567895", "1993-11-12", "Jl. Kenanga No. 2", "HR Assistant"),
                ("eko", "Eko Prasetyo", "Finance", "081234567896", "1990-01-20", "Jl. Kamboja No. 10", "Financial Analyst"),
                ("ratna", "Ratna Sari", "Operations", "081234567897", "1994-06-18", "Jl. Dahlia No. 15", "Admin Ops"),
                ("joko", "Joko Widodo", "IT Support", "081234567898", "1980-02-14", "Jl. Solo No. 1", "IT Manager"),
                ("maya", "Maya Indah", "Human Resources", "081234567899", "1991-09-05", "Jl. Bandung No. 22", "Recruiter"),
                ("dedi", "Dedi Kusnadi", "Finance", "081234567890", "1987-04-22", "Jl. Jakarta No. 40", "Finance Manager"),
                ("linda", "Linda Permata", "Operations", "081234567891", "1996-10-30", "Jl. Surabaya No. 7", "Staff Ops")
            ]
            
            # Get department mapping
            dept_map = {d.name: d.id for d in Department.query.all()}
            
            for username, full_name, dept_name, phone, birth, addr, pos in dummy_users:
                hashed_pw = generate_password_hash("password123", method='pbkdf2:sha256')
                new_user = User(
                    username=username,
                    password=hashed_pw,
                    full_name=full_name,
                    phone_number=phone,
                    birth_date=birth,
                    address=addr,
                    position=pos,
                    department_id=dept_map.get(dept_name),
                    role='user',
                    qr_code_data=f"USER_{username.upper()}"
                )
                db.session.add(new_user)
                
            # Add dummy assets (Photo 2 reference)
            dummy_assets = [
                ("1043", "00", "06", "Pilih...", "00", "00", "00", "00", "00", "2025", "Pilih...", "106", "UPS HIBAH 6", "UPS", "Lab Multimedia", "UPS PP-PTS202506", "Baik"),
                ("1043", "00", "06", "Pilih...", "00", "00", "00", "00", "00", "2025", "Pilih...", "105", "UPS HIBAH 5", "UPS", "Lab Multimedia", "UPS PP-PTS202505", "Baik"),
                ("1043", "00", "06", "Pilih...", "00", "00", "00", "00", "00", "2025", "Pilih...", "104", "UPS HIBAH 4", "UPS", "Lab Multimedia", "UPS PP-PTS202504", "Baik"),
                ("1043", "00", "06", "Pilih...", "00", "00", "00", "00", "00", "2025", "Pilih...", "103", "UPS HIBAH 3", "UPS", "Lab Multimedia", "UPS PP-PTS202503", "Baik"),
                ("1043", "00", "06", "Pilih...", "00", "00", "00", "00", "00", "2025", "Pilih...", "102", "UPS HIBAH 2", "UPS", "Lab Multimedia", "UPS PP-PTS202502", "Baik")
            ]
            
            for ya, re, fa, pr, ru, go, bi, ke, su, ta, ur, no, name, cat, loc, desc, cond in dummy_assets:
                # Format code for QR
                code = f"{ya} {re} {fa} {pr} {ru} {go} {bi} {ke} {su} {ta} {no}"
                new_asset = Asset(
                    yayasan=ya, rektorat=re, fakultas=fa, prodi=pr, ruangan=ru,
                    golongan=go, bidang=bi, kelompok=ke, sub_kel=su, tahun=ta,
                    urutan_ruangan=ur, nomor_urut=no,
                    name=name, category=cat, location_desc=loc, description=desc, condition=cond,
                    qr_data=code
                )
                db.session.add(new_asset)
                
            db.session.commit()
            print("Admin user, Departments, Dummy Users, and Assets created!")
            
    print("\n" + "="*50)
    print("SERVER SEDANG BERJALAN!")
    print("Akses website di: http://localhost:5000")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
