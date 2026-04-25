from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_caching import Cache
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import jwt
import os
from functools import wraps
import redis
from celery import Celery
import csv
import io
from flask_mail import Mail, Message
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital_management.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Cache configuration (fallback without Redis)
try:
    import redis
    app.config['CACHE_TYPE'] = 'redis'
    app.config['CACHE_REDIS_URL'] = 'redis://localhost:6379/0'
    app.config['CACHE_DEFAULT_TIMEOUT'] = 300
except:
    app.config['CACHE_TYPE'] = 'simple'
    app.config['CACHE_DEFAULT_TIMEOUT'] = 300

# Celery configuration (fallback without Redis)
try:
    import redis
    app.config['CELERY_BROKER_URL'] = 'redis://localhost:6379/0'
    app.config['CELERY_RESULT_BACKEND'] = 'redis://localhost:6379/0'
except:
    app.config['CELERY_BROKER_URL'] = 'memory://'
    app.config['CELERY_RESULT_BACKEND'] = 'cache+memory://'

# Mail configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'your-email@gmail.com'
app.config['MAIL_PASSWORD'] = 'your-app-password'

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
cache = Cache(app)
mail = Mail(app)
CORS(app)

# Initialize Celery
celery = Celery(app.name, broker=app.config['CELERY_BROKER_URL'])
celery.conf.update(app.config)

# JWT Secret Key
JWT_SECRET_KEY = 'jwt-secret-key'

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), nullable=False)  # 'admin', 'doctor', 'patient'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    doctor_profile = db.relationship('Doctor', backref='user', uselist=False)
    patient_profile = db.relationship('Patient', backref='user', uselist=False)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    doctors = db.relationship('Doctor', backref='department')

class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    license_number = db.Column(db.String(50), unique=True)
    years_of_experience = db.Column(db.Integer)
    consultation_fee = db.Column(db.Float)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='doctor')
    availabilities = db.relationship('DoctorAvailability', backref='doctor')
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    blood_group = db.Column(db.String(5))
    emergency_contact = db.Column(db.String(20))
    medical_history = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='patient')
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    appointment_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), default='booked')  # 'booked', 'completed', 'cancelled'
    symptoms = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    treatment = db.relationship('Treatment', backref='appointment', uselist=False)

class Treatment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'), nullable=False)
    diagnosis = db.Column(db.Text, nullable=False)
    prescription = db.Column(db.Text)
    notes = db.Column(db.Text)
    follow_up_date = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class DoctorAvailability(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Simple authentication decorator for API routes
def api_login_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        return f(current_user, *args, **kwargs)
    return decorated

# Role-based access control decorators
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required!', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def doctor_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'doctor':
            flash('Doctor access required!', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def patient_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'patient':
            flash('Patient access required!', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif current_user.role == 'doctor':
            return redirect(url_for('doctor_dashboard'))
        else:
            return redirect(url_for('patient_dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Login successful!', 'success')
            
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            else:
                return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        date_of_birth = request.form.get('date_of_birth')
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        # Check if user already exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already exists!', 'danger')
            return render_template('register.html')
        
        # Create new user
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role='patient'
        )
        db.session.add(user)
        db.session.commit()
        
        # Create patient profile
        patient = Patient(
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=datetime.strptime(date_of_birth, '%Y-%m-%d').date(),
            gender=gender,
            phone=phone,
            address=address
        )
        db.session.add(patient)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out!', 'info')
    return redirect(url_for('index'))

# Admin Routes
@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    today_appointments = Appointment.query.filter_by(appointment_date=datetime.now().date()).count()
    
    return render_template('admin/dashboard.html', 
                         total_doctors=total_doctors,
                         total_patients=total_patients,
                         total_appointments=total_appointments,
                         today_appointments=today_appointments)

@app.route('/admin/doctors')
@login_required
@admin_required
def admin_manage_doctors():
    doctors = Doctor.query.all()
    departments = Department.query.all()
    return render_template('admin/doctors.html', doctors=doctors, departments=departments)

@app.route('/admin/patients')
@login_required
@admin_required
def admin_manage_patients():
    patients = Patient.query.all()
    return render_template('admin/patients.html', patients=patients)

@app.route('/api/doctor/profile', methods=['PUT'])
@login_required
def api_update_doctor_profile():
    if current_user.role != 'doctor':
        return jsonify({'message': 'Doctor access required'}), 403
    
    doctor = current_user.doctor_profile
    data = request.get_json()
    
    try:
        # Update doctor fields
        if data.get('first_name'):
            doctor.first_name = data.get('first_name')
        if data.get('last_name'):
            doctor.last_name = data.get('last_name')
        if data.get('department_id'):
            doctor.department_id = data.get('department_id')
        if data.get('specialization'):
            doctor.specialization = data.get('specialization')
        if data.get('phone'):
            doctor.phone = data.get('phone')
        if data.get('years_of_experience'):
            doctor.years_of_experience = data.get('years_of_experience')
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Profile updated successfully'
        })
    except Exception as e:
        print(f"ERROR: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error updating profile: {str(e)}'
        }), 500


@app.route('/api/patient-details/<int:patient_id>')
@api_login_required
def api_get_patient_details(current_user, patient_id):
    # Allow doctors and admins to view patient details
    if current_user.role not in ['doctor', 'admin']:
        return jsonify({'message': 'Access denied'}), 403
    
    patient = Patient.query.get_or_404(patient_id)
    return jsonify({
        'id': patient.id,
        'first_name': patient.first_name,
        'last_name': patient.last_name,
        'gender': patient.gender,
        'date_of_birth': patient.date_of_birth.strftime('%Y-%m-%d') if patient.date_of_birth else None,
        'blood_group': patient.blood_group,
        'phone': patient.phone,
        'emergency_contact': patient.emergency_contact,
        'address': patient.address,
        'email': patient.user.email if patient.user else None
    })

@app.route('/api/admin/patients/<int:patient_id>')
@login_required
def api_get_patient(current_user, patient_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    patient = Patient.query.get_or_404(patient_id)
    return jsonify({
        'id': patient.id,
        'first_name': patient.first_name,
        'last_name': patient.last_name,
        'gender': patient.gender,
        'date_of_birth': patient.date_of_birth.strftime('%Y-%m-%d') if patient.date_of_birth else None,
        'blood_group': patient.blood_group,
        'phone': patient.phone,
        'emergency_contact': patient.emergency_contact,
        'address': patient.address,
        'email': patient.user.email if patient.user else None
    })

@app.route('/api/admin/patients/<int:patient_id>', methods=['PUT'])
@api_login_required
def api_update_patient(current_user, patient_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    patient = Patient.query.get_or_404(patient_id)
    data = request.get_json()
    
    patient.first_name = data.get('first_name', patient.first_name)
    patient.last_name = data.get('last_name', patient.last_name)
    patient.gender = data.get('gender', patient.gender)
    patient.phone = data.get('phone', patient.phone)
    patient.blood_group = data.get('blood_group', patient.blood_group)
    patient.emergency_contact = data.get('emergency_contact', patient.emergency_contact)
    patient.address = data.get('address', patient.address)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Patient updated successfully',
        'patient': {
            'id': patient.id,
            'first_name': patient.first_name,
            'last_name': patient.last_name,
            'gender': patient.gender,
            'blood_group': patient.blood_group,
            'phone': patient.phone,
            'emergency_contact': patient.emergency_contact,
            'address': patient.address
        }
    })

@app.route('/api/admin/patients/<int:patient_id>', methods=['DELETE'])
@api_login_required
def api_delete_patient(current_user, patient_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    patient = Patient.query.get_or_404(patient_id)
    
    # Check if patient has appointments or treatments
    appointments = Appointment.query.filter_by(patient_id=patient.id).all()
    treatments = Treatment.query.join(Appointment).filter(Appointment.patient_id == patient.id).all()
    
    if appointments or treatments:
        return jsonify({
            'success': False,
            'message': 'Cannot delete patient with existing appointments or treatments. Please delete associated records first.'
        }), 400
    
    try:
        db.session.delete(patient)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Patient deleted successfully'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error deleting patient: {str(e)}'
        }), 500

@app.route('/api/admin/patients', methods=['POST'])
@api_login_required
def api_create_patient(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    data = request.get_json()
    
    # Create user account first
    user = User(
        username=data.get('username'),
        email=data.get('email'),
        role='patient'
    )
    user.set_password(data.get('password'))
    db.session.add(user)
    db.session.commit()
    
    # Create patient profile
    patient = Patient(
        user_id=user.id,
        first_name=data.get('first_name'),
        last_name=data.get('last_name'),
        gender=data.get('gender'),
        date_of_birth=datetime.strptime(data.get('date_of_birth'), '%Y-%m-%d').date() if data.get('date_of_birth') else None,
        blood_group=data.get('blood_group'),
        phone=data.get('phone'),
        emergency_contact=data.get('emergency_contact'),
        address=data.get('address')
    )
    db.session.add(patient)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Patient created successfully',
        'patient': {
            'id': patient.id,
            'first_name': patient.first_name,
            'last_name': patient.last_name,
            'gender': patient.gender,
            'blood_group': patient.blood_group,
            'phone': patient.phone,
            'emergency_contact': patient.emergency_contact,
            'address': patient.address
        }
    })

@app.route('/api/admin/patients/export', methods=['POST'])
@api_login_required
def api_export_patients(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    patients = Patient.query.all()
    export_data = []
    
    for patient in patients:
        export_data.append({
            'ID': patient.id,
            'Name': patient.full_name,
            'Gender': patient.gender,
            'Date of Birth': patient.date_of_birth.strftime('%Y-%m-%d') if patient.date_of_birth else '',
            'Blood Group': patient.blood_group or '',
            'Phone': patient.phone or '',
            'Email': patient.user.email if patient.user else '',
            'Emergency Contact': patient.emergency_contact or '',
            'Address': patient.address or '',
            'Registered': patient.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    return jsonify({
        'success': True,
        'message': 'Patients data exported successfully',
        'data': export_data
    })

@app.route('/admin/appointments')
@login_required
@admin_required
def admin_manage_appointments():
    appointments = Appointment.query.order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).all()
    return render_template('admin/appointments.html', appointments=appointments)

@app.route('/admin/departments')
@login_required
@admin_required
def admin_manage_departments():
    departments = Department.query.all()
    return render_template('admin/departments.html', departments=departments)

# Doctor Routes
@app.route('/doctor/dashboard')
@login_required
@doctor_required
def doctor_dashboard():
    doctor = current_user.doctor_profile
    today = datetime.now().date()
    
    # Get today's appointments
    today_appointments = Appointment.query.filter_by(
        doctor_id=doctor.id,
        appointment_date=today
    ).order_by(Appointment.appointment_time).all()
    
    # Get week's appointments
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    week_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date >= week_start,
        Appointment.appointment_date <= week_end
    ).all()
    
    # Get total patients
    total_patients = db.session.query(Patient).join(Appointment).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().count()
    
    # Get pending appointments
    pending_appointments = Appointment.query.filter_by(
        doctor_id=doctor.id,
        status='booked'
    ).filter(Appointment.appointment_date >= today).all()
    
    # Get recent patients
    recent_patients = db.session.query(Patient).join(Appointment).filter(
        Appointment.doctor_id == doctor.id
    ).order_by(Appointment.created_at.desc()).distinct().limit(10).all()
    
    return render_template('doctor/dashboard.html',
                         today_appointments=today_appointments,
                         week_appointments=week_appointments,
                         total_patients=total_patients,
                         pending_appointments=pending_appointments,
                         recent_patients=recent_patients)

@app.route('/doctor/appointments')
@login_required
@doctor_required
def doctor_manage_appointments():
    doctor = current_user.doctor_profile
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(
        Appointment.appointment_date.desc(), 
        Appointment.appointment_time.desc()
    ).all()
    
    # Get all patients for the add appointment modal
    patients = Patient.query.all()
    
    return render_template('doctor/appointments.html', appointments=appointments, patients=patients)

@app.route('/doctor/patients')
@login_required
@doctor_required
def doctor_manage_patients():
    doctor = current_user.doctor_profile
    patients = db.session.query(Patient).join(Appointment).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().all()
    return render_template('doctor/patients.html', patients=patients)

@app.route('/doctor/availability')
@login_required
@doctor_required
def doctor_manage_availability():
    doctor = current_user.doctor_profile
    
    # Get next 5 days data
    from datetime import date, timedelta
    today = date.today()
    
    next_days = []
    for i in range(5):
        current_day = today + timedelta(days=i)
        availability = DoctorAvailability.query.filter_by(
            doctor_id=doctor.id,
            date=current_day
        ).first()
        
        next_days.append({
            'date': current_day,
            'name': current_day.strftime('%A'),
            'availability': availability
        })
    
    # Generate time slots from 9:00 AM to 6:00 PM with 1-hour intervals
    time_slots = []
    for hour in range(9, 19):  # 9 AM to 6 PM
        time_str = f"{hour:02d}:00"
        time_slots.append(time_str)
    
    return render_template('doctor/availability.html', doctor=doctor, next_days=next_days, time_slots=time_slots)

@app.route('/api/doctor/availability-slots', methods=['GET'])
@login_required
@doctor_required
def api_get_availability_slots():
    doctor = current_user.doctor_profile
    
    # Get all availability slots for the next 5 days
    from datetime import date, timedelta
    today = date.today()
    
    slots = []
    for i in range(5):
        current_day = today + timedelta(days=i)
        availabilities = DoctorAvailability.query.filter_by(
            doctor_id=doctor.id,
            date=current_day,
            is_available=True
        ).all()
        
        for availability in availabilities:
            # Generate hourly slots between start and end time
            start_hour = availability.start_time.hour
            end_hour = availability.end_time.hour
            
            for hour in range(start_hour, end_hour):
                time_str = f"{hour:02d}:00"
                slots.append({
                    'date': current_day.strftime('%Y-%m-%d'),
                    'time': time_str
                })
    
    return jsonify({
        'success': True,
        'slots': slots
    })

@app.route('/api/doctor/availability-slots', methods=['POST'])
@login_required
@doctor_required
def api_save_availability_slots():
    doctor = current_user.doctor_profile
    data = request.get_json()
    
    if not data or 'slots' not in data:
        return jsonify({
            'success': False,
            'message': 'No slots provided'
        }), 400
    
    try:
        # Clear existing availability for the next 5 days
        from datetime import date, timedelta
        today = date.today()
        
        for i in range(5):
            current_day = today + timedelta(days=i)
            DoctorAvailability.query.filter_by(
                doctor_id=doctor.id,
                date=current_day
            ).delete()
        
        # Group slots by date and create availability records
        slots_by_date = {}
        for slot in data['slots']:
            date_str = slot['date']
            time_str = slot['time']
            hour = int(time_str.split(':')[0])
            
            if date_str not in slots_by_date:
                slots_by_date[date_str] = []
            slots_by_date[date_str].append(hour)
        
        # Create availability records
        for date_str, hours in slots_by_date.items():
            if hours:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                start_hour = min(hours)
                end_hour = max(hours) + 1  # End time is exclusive
                
                availability = DoctorAvailability(
                    doctor_id=doctor.id,
                    date=date_obj,
                    start_time=datetime.strptime(f"{start_hour:02d}:00", '%H:%M').time(),
                    end_time=datetime.strptime(f"{end_hour:02d}:00", '%H:%M').time(),
                    is_available=True
                )
                db.session.add(availability)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Availability saved successfully'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Error saving availability: {str(e)}'
        }), 500

@app.route('/api/doctor/toggle-availability', methods=['POST'])
@login_required
@doctor_required
def api_toggle_availability():
    doctor = current_user.doctor_profile
    doctor.is_available = not doctor.is_available
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Doctor is now {"available" if doctor.is_available else "unavailable"}'
    })

@app.route('/api/doctor/patients/<int:patient_id>')
@login_required
@doctor_required
def api_doctor_get_patient_details(patient_id):
    doctor = current_user.doctor_profile
    
    # Verify this patient belongs to the current doctor
    patient = Patient.query.join(Appointment).filter(
        Patient.id == patient_id,
        Appointment.doctor_id == doctor.id
    ).first_or_404()
    
    return jsonify({
        'id': patient.id,
        'full_name': patient.full_name,
        'gender': patient.gender,
        'date_of_birth': patient.date_of_birth.strftime('%d %b %Y') if patient.date_of_birth else 'N/A',
        'blood_group': patient.blood_group or 'N/A',
        'phone': patient.phone or 'N/A',
        'email': patient.user.email if patient.user else 'N/A',
        'address': patient.address or 'N/A',
        'emergency_contact': patient.emergency_contact or 'N/A',
        'medical_history': patient.medical_history or 'N/A'
    })

@app.route('/api/doctor/patients/<int:patient_id>/history')
@login_required
@doctor_required
def api_doctor_get_patient_history(patient_id):
    doctor = current_user.doctor_profile
    
    # Verify this patient belongs to the current doctor
    patient = Patient.query.join(Appointment).filter(
        Patient.id == patient_id,
        Appointment.doctor_id == doctor.id
    ).first_or_404()
    
    # Get all treatments for this patient with current doctor
    treatments = db.session.query(Treatment).join(Appointment).filter(
        Appointment.patient_id == patient_id,
        Appointment.doctor_id == doctor.id
    ).order_by(Treatment.created_at.desc()).all()
    
    history_data = []
    for treatment in treatments:
        history_data.append({
            'treatment_id': treatment.id,
            'appointment_date': treatment.appointment.appointment_date.strftime('%d %b %Y'),
            'appointment_time': treatment.appointment.appointment_time.strftime('%I:%M %p'),
            'diagnosis': treatment.diagnosis,
            'prescription': treatment.prescription or 'N/A',
            'notes': treatment.notes or 'N/A',
            'follow_up_date': treatment.follow_up_date.strftime('%d %b %Y') if treatment.follow_up_date else 'N/A',
            'created_at': treatment.created_at.strftime('%d %b %Y %I:%M %p')
        })
    
    return jsonify(history_data)

@app.route('/doctor/profile')
@login_required
@doctor_required
def doctor_profile():
    doctor = current_user.doctor_profile
    departments = Department.query.all()
    return render_template('doctor/profile.html', doctor=doctor, departments=departments)

# Patient Routes
@app.route('/patient/book-appointment')
@login_required
@patient_required
def patient_book_appointment():
    return render_template('app.html')

@app.route('/api/user/profile')
@login_required
def api_user_profile():
    user = current_user
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role,
        'full_name': user.patient_profile.full_name if user.patient_profile else user.doctor_profile.full_name if user.doctor_profile else user.username
    })

@app.route('/api/patient/dashboard')
@login_required
@patient_required
def api_patient_dashboard():
    patient = current_user.patient_profile
    today = datetime.now().date()
    
    # Get upcoming appointments
    upcoming_appointments = Appointment.query.filter_by(
        patient_id=patient.id,
        status='booked'
    ).filter(Appointment.appointment_date >= today).order_by(
        Appointment.appointment_date,
        Appointment.appointment_time
    ).all()
    
    # Get completed appointments
    completed_appointments = Appointment.query.filter_by(
        patient_id=patient.id,
        status='completed'
    ).order_by(Appointment.appointment_date.desc()).all()
    
    # Get total appointments
    total_appointments = Appointment.query.filter_by(patient_id=patient.id).count()
    
    # Get total treatments
    total_treatments = db.session.query(Treatment).join(Appointment).filter(
        Appointment.patient_id == patient.id
    ).count()
    
    # Get recent treatments
    recent_treatments = db.session.query(Treatment).join(Appointment).filter(
        Appointment.patient_id == patient.id
    ).order_by(Treatment.created_at.desc()).limit(5).all()
    
    # Get all departments
    departments = Department.query.all()
    
    return jsonify({
        'total_appointments': total_appointments,
        'completed_appointments': [{
            'id': apt.id,
            'doctor': apt.doctor.full_name,
            'date': apt.appointment_date.strftime('%d %b %Y'),
            'time': apt.appointment_time.strftime('%I:%M %p'),
            'department': apt.doctor.department.name if apt.doctor.department else 'N/A'
        } for apt in completed_appointments],
        'total_treatments': total_treatments,
        'upcoming_appointments': [{
            'id': apt.id,
            'doctor': apt.doctor.full_name,
            'date': apt.appointment_date.strftime('%d %b %Y'),
            'time': apt.appointment_time.strftime('%I:%M %p'),
            'department': apt.doctor.department.name if apt.doctor.department else 'N/A',
            'doctor': {
                'full_name': apt.doctor.full_name,
                'department': {
                    'name': apt.doctor.department.name if apt.doctor.department else None
                }
            },
            'appointment_date': apt.appointment_date.strftime('%Y-%m-%d'),
            'appointment_time': apt.appointment_time.strftime('%H:%M:%S')
        } for apt in upcoming_appointments],
        'recent_treatments': [{
            'id': treatment.id,
            'diagnosis': treatment.diagnosis,
            'created_at': treatment.created_at.strftime('%Y-%m-%d'),
            'appointment': {
                'doctor': {
                    'full_name': treatment.appointment.doctor.full_name
                }
            }
        } for treatment in recent_treatments],
        'departments': [{
            'id': dept.id,
            'name': dept.name,
            'description': dept.description
        } for dept in departments]
    })

@app.route('/patient/dashboard')
@login_required
@patient_required
def patient_dashboard():
    return render_template('app.html')

@app.route('/patient/appointments')
@login_required
@patient_required
def patient_manage_appointments():
    return render_template('app.html')

@app.route('/patient/treatment-history')
@login_required
@patient_required
def patient_treatment_history():
    return render_template('app.html')

@app.route('/patient/profile')
@login_required
@patient_required
def patient_profile():
    return render_template('app.html')

# API Routes
@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    user = User.query.filter_by(username=username).first()
    
    if user and check_password_hash(user.password_hash, password):
        token = jwt.encode({
            'user_id': user.id,
            'role': user.role,
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, JWT_SECRET_KEY)
        
        return jsonify({
            'token': token,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role
            }
        })
    
    return jsonify({'message': 'Invalid credentials'}), 401

@app.route('/api/departments')
def api_departments():
    departments = Department.query.all()
    return jsonify([{
        'id': dept.id,
        'name': dept.name,
        'description': dept.description
    } for dept in departments])

@app.route('/api/doctors')
def api_doctors():
    department_id = request.args.get('department_id')
    query = Doctor.query.filter_by(is_available=True)
    
    if department_id:
        query = query.filter_by(department_id=department_id)
    
    doctors = query.all()
    return jsonify([{
        'id': doc.id,
        'name': doc.full_name,
        'specialization': doc.specialization,
        'department': doc.department.name if doc.department else None,
        'consultation_fee': doc.consultation_fee
    } for doc in doctors])

@app.route('/api/doctors/<int:doctor_id>/availability')
def api_doctor_availability(doctor_id):
    from datetime import date, timedelta
    
    doctor = Doctor.query.get_or_404(doctor_id)
    
    # Get availability for next 5 days (matching doctor's availability setup)
    today = date.today()
    end_date = today + timedelta(days=5)
    
    availability_data = []
    
    for current_date in range((end_date - today).days + 1):
        check_date = today + timedelta(days=current_date)
        
        # Get doctor's availability for this date (only explicitly set availability)
        availabilities = DoctorAvailability.query.filter_by(
            doctor_id=doctor_id,
            date=check_date,
            is_available=True
        ).all()
        
        if availabilities:
            # Get existing appointments for this date
            existing_appointments = Appointment.query.filter_by(
                doctor_id=doctor_id,
                appointment_date=check_date,
                status='booked'
            ).all()
            
            # Consolidate all availability records for this date
            # Find the earliest start time and latest end time across all records
            earliest_start = min(avail.start_time for avail in availabilities)
            latest_end = max(avail.end_time for avail in availabilities)
            
            # Generate hourly slots from the consolidated time range
            time_slots = []
            
            for hour in range(earliest_start.hour, latest_end.hour):
                time_str = f"{hour:02d}:00"
                
                # Check if this slot is already booked
                is_booked = any(
                    apt.appointment_time.strftime('%H:%M') == time_str 
                    for apt in existing_appointments
                )
                
                # Only add slot if it's not booked
                if not is_booked:
                    time_slots.append(time_str)
            
            # Only add date to availability_data if there are actually available slots
            if time_slots:
                availability_data.append({
                    'date': check_date.strftime('%Y-%m-%d'),
                    'day_name': check_date.strftime('%A'),
                    'time_slots': sorted(time_slots)  # Sort time slots
                })
    
    return jsonify({
        'doctor_id': doctor_id,
        'doctor_name': doctor.full_name,
        'availability': availability_data
    })

@app.route('/api/appointments', methods=['POST'])
@api_login_required
def api_create_appointment(current_user):
    if current_user.role != 'patient':
        return jsonify({'message': 'Only patients can book appointments'}), 403
    
    data = request.get_json()
    doctor_id = data.get('doctor_id')
    appointment_date = datetime.strptime(data.get('appointment_date'), '%Y-%m-%d').date()
    appointment_time = datetime.strptime(data.get('appointment_time'), '%H:%M').time()
    symptoms = data.get('symptoms', '')
    
    # Check for appointment conflicts
    existing_appointment = Appointment.query.filter_by(
        doctor_id=doctor_id,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        status='booked'
    ).first()
    
    if existing_appointment:
        return jsonify({'message': 'This time slot is already booked'}), 400
    
    # Create appointment
    appointment = Appointment(
        patient_id=current_user.patient_profile.id,
        doctor_id=doctor_id,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        symptoms=symptoms
    )
    
    db.session.add(appointment)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'appointment': {
            'id': appointment.id,
            'date': appointment.appointment_date,
            'time': appointment.appointment_time.strftime('%H:%M'),
            'doctor': appointment.doctor.full_name
        }
    })



@app.route('/api/patient/treatments/<int:treatment_id>')
@api_login_required
def api_get_treatment_details(current_user, treatment_id):
    # Get treatment with appointment and doctor details
    treatment = Treatment.query.get_or_404(treatment_id)
    
    # Check if treatment belongs to current patient
    if treatment.appointment.patient_id != current_user.patient_profile.id:
        return jsonify({'message': 'Access denied'}), 403
    
    # Debug logging
    print(f"DEBUG: Treatment {treatment_id} - follow_up_date: {treatment.follow_up_date}")
    print(f"DEBUG: Treatment type: {type(treatment.follow_up_date)}")
    
    return jsonify({
        'id': treatment.id,
        'appointment_date': treatment.appointment.appointment_date.strftime('%d %b %Y'),
        'doctor_name': treatment.appointment.doctor.full_name,
        'department': treatment.appointment.doctor.department.name,
        'diagnosis': treatment.diagnosis,
        'prescription': treatment.prescription,
        'notes': treatment.notes,
        'follow_up_date': treatment.follow_up_date.strftime('%d %b %Y') if treatment.follow_up_date else None,
        'created_at': treatment.created_at.strftime('%d %b %Y at %I:%M %p')
    })

@app.route('/api/patient/treatments/<int:treatment_id>/prescription')
@api_login_required
def api_download_prescription(current_user, treatment_id):
    # Get treatment and check if it belongs to current patient
    treatment = Treatment.query.get_or_404(treatment_id)
    
    if treatment.appointment.patient_id != current_user.patient_profile.id:
        return jsonify({'message': 'Access denied'}), 403
    
    return jsonify({
        'prescription': treatment.prescription,
        'treatment_id': treatment_id
    })

@app.route('/api/appointments/<int:appointment_id>')
@login_required
def api_get_appointment_details(current_user, appointment_id):
    # Get appointment and verify it belongs to current patient
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.patient_id != current_user.patient_profile.id:
        return jsonify({'message': 'Access denied'}), 403
    
    return jsonify({
        'id': appointment.id,
        'doctor': appointment.doctor.full_name,
        'date': appointment.appointment_date.strftime('%d %b %Y'),
        'time': appointment.appointment_time.strftime('%I:%M %p'),
        'status': appointment.status,
        'symptoms': appointment.symptoms,
        'department': appointment.doctor.department.name if appointment.doctor.department else 'N/A'
    })

@app.route('/api/appointments/<int:appointment_id>/treatment', methods=['POST'])
@api_login_required
def api_add_treatment(current_user, appointment_id):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can add treatments'}), 403
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != current_user.doctor_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    data = request.get_json()
    
    # Create or update treatment
    if appointment.treatment:
        treatment = appointment.treatment
        treatment.diagnosis = data.get('diagnosis', treatment.diagnosis)
        treatment.prescription = data.get('prescription', treatment.prescription)
        treatment.notes = data.get('notes', treatment.notes)
    else:
        treatment = Treatment(
            appointment_id=appointment_id,
            diagnosis=data.get('diagnosis'),
            prescription=data.get('prescription'),
            notes=data.get('notes')
        )
        db.session.add(treatment)
    
    appointment.status = 'completed'
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/api/doctor/availability', methods=['POST'])
@api_login_required
def api_add_availability(current_user):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can add availability'}), 403
    
    data = request.get_json()
    doctor_id = current_user.doctor_profile.id
    
    availability = DoctorAvailability(
        doctor_id=doctor_id,
        date=datetime.strptime(data.get('date'), '%Y-%m-%d').date(),
        start_time=datetime.strptime(data.get('start_time'), '%H:%M').time(),
        end_time=datetime.strptime(data.get('end_time'), '%H:%M').time(),
        is_available=data.get('is_available', True)
    )
    db.session.add(availability)
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/doctor/availability/<int:availability_id>')
@api_login_required
def api_get_availability(current_user, availability_id):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can view availability'}), 403
    
    availability = DoctorAvailability.query.get_or_404(availability_id)
    
    # Check if this belongs to the current doctor
    if availability.doctor_id != current_user.doctor_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    return jsonify({
        'id': availability.id,
        'date': availability.date.strftime('%Y-%m-%d'),
        'start_time': availability.start_time.strftime('%H:%M'),
        'end_time': availability.end_time.strftime('%H:%M'),
        'is_available': availability.is_available
    })

@app.route('/api/doctor/availability/<int:availability_id>', methods=['PUT'])
@api_login_required
def api_update_availability(current_user, availability_id):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can update availability'}), 403
    
    availability = DoctorAvailability.query.get_or_404(availability_id)
    
    # Check if this belongs to the current doctor
    if availability.doctor_id != current_user.doctor_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    data = request.get_json()
    
    availability.date = datetime.strptime(data.get('date'), '%Y-%m-%d').date()
    availability.start_time = datetime.strptime(data.get('start_time'), '%H:%M').time()
    availability.end_time = datetime.strptime(data.get('end_time'), '%H:%M').time()
    availability.is_available = data.get('is_available', True)
    
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/doctor/appointments', methods=['POST'])
@api_login_required
def api_doctor_create_appointment(current_user):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Doctor access required'}), 403
    
    data = request.get_json()
    
    appointment = Appointment(
        doctor_id=current_user.doctor_profile.id,
        patient_id=data.get('patient_id'),
        appointment_date=datetime.strptime(data.get('appointment_date'), '%Y-%m-%d').date(),
        appointment_time=datetime.strptime(data.get('appointment_time'), '%H:%M').time(),
        symptoms=data.get('symptoms'),
        status='booked'
    )
    db.session.add(appointment)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Appointment created successfully',
        'appointment': {
            'id': appointment.id,
            'patient_id': appointment.patient_id,
            'appointment_date': appointment.appointment_date.strftime('%Y-%m-%d'),
            'appointment_time': appointment.appointment_time.strftime('%H:%M'),
            'symptoms': appointment.symptoms,
            'status': appointment.status
        }
    })

@app.route('/api/doctor/appointments/<int:appointment_id>')
@api_login_required
def api_get_appointment(current_user, appointment_id):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can view appointments'}), 403
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if this belongs to the current doctor
    if appointment.doctor_id != current_user.doctor_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    return jsonify({
        'id': appointment.id,
        'patient_name': appointment.patient.full_name,
        'appointment_date': appointment.appointment_date.strftime('%d %b %Y'),
        'appointment_time': appointment.appointment_time.strftime('%I:%M %p'),
        'symptoms': appointment.symptoms,
        'status': appointment.status
    })

@app.route('/api/doctor/appointments/<int:appointment_id>/complete', methods=['POST'])
@api_login_required
def api_doctor_complete_appointment(current_user, appointment_id):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can complete appointments'}), 403
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != current_user.doctor_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    appointment.status = 'completed'
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/appointments/<int:appointment_id>/cancel', methods=['POST'])
@api_login_required
def api_cancel_appointment(current_user, appointment_id):
    if current_user.role != 'patient':
        return jsonify({'message': 'Only patients can cancel their appointments'}), 403
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.patient_id != current_user.patient_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    if appointment.status != 'booked':
        return jsonify({'message': 'Cannot cancel an appointment that is not booked'}), 400
    
    appointment.status = 'cancelled'
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/doctor/appointments/<int:appointment_id>/cancel', methods=['POST'])
@api_login_required
def api_doctor_cancel_appointment(current_user, appointment_id):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can cancel appointments'}), 403
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != current_user.doctor_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    appointment.status = 'cancelled'
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/doctor/availability/<int:availability_id>', methods=['DELETE'])
@api_login_required
def api_delete_availability(current_user, availability_id):
    if current_user.role != 'doctor':
        return jsonify({'message': 'Only doctors can delete availability'}), 403
    
    availability = DoctorAvailability.query.get_or_404(availability_id)
    
    # Check if this belongs to the current doctor
    if availability.doctor_id != current_user.doctor_profile.id:
        return jsonify({'message': 'Unauthorized'}), 403
    
    db.session.delete(availability)
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/patient/appointments')
@login_required
@patient_required
def api_patient_appointments():
    try:
        # Get patient profile safely
        patient = current_user.patient_profile
        if not patient:
            print("DEBUG: No patient profile found for user:", current_user.username)
            return jsonify([])
        
        print(f"DEBUG: Patient {patient.id} ({patient.full_name}) requesting appointments")
        
        # Get appointments with explicit joins to avoid lazy loading issues
        appointments = db.session.query(Appointment).join(Doctor).join(Department, Doctor.department_id == Department.id, isouter=True).filter(
            Appointment.patient_id == patient.id
        ).order_by(
            Appointment.appointment_date.desc(), 
            Appointment.appointment_time.desc()
        ).all()
        
        print(f"DEBUG: Found {len(appointments)} appointments for patient {patient.id}")
        
        result = []
        for apt in appointments:
            try:
                # Build doctor info safely
                doctor_info = {
                    'full_name': 'Unknown Doctor',
                    'specialization': 'Unknown',
                    'department': {'name': 'N/A'}
                }
                
                if apt.doctor:
                    doctor_info['full_name'] = apt.doctor.full_name or 'Unknown Doctor'
                    doctor_info['specialization'] = apt.doctor.specialization or 'Unknown'
                    
                    if apt.doctor.department:
                        doctor_info['department']['name'] = apt.doctor.department.name or 'N/A'
                
                appointment_data = {
                    'id': apt.id,
                    'doctor': doctor_info,
                    'appointment_date': apt.appointment_date.strftime('%Y-%m-%d') if apt.appointment_date else '',
                    'appointment_time': apt.appointment_time.strftime('%H:%M:%S') if apt.appointment_time else '',
                    'status': apt.status or 'unknown',
                    'treatment': {
                        'id': apt.treatment.id if apt.treatment else None
                    }
                }
                result.append(appointment_data)
                
            except Exception as e:
                print(f"DEBUG: Error processing appointment {apt.id}: {e}")
                # Add minimal data even if there's an error
                result.append({
                    'id': apt.id,
                    'doctor': {'full_name': 'Error Loading', 'specialization': 'Error', 'department': {'name': 'Error'}},
                    'appointment_date': apt.appointment_date.strftime('%Y-%m-%d') if apt.appointment_date else '',
                    'appointment_time': apt.appointment_time.strftime('%H:%M:%S') if apt.appointment_time else '',
                    'status': apt.status or 'unknown',
                    'treatment': {'id': None}
                })
        
        print(f"DEBUG: Successfully returning {len(result)} appointments")
        return jsonify(result)
        
    except Exception as e:
        print(f"DEBUG: Critical API Error: {e}")
        import traceback
        print(f"DEBUG: Full traceback: {traceback.format_exc()}")
        
        # Return empty array instead of error to prevent frontend issues
        return jsonify([])

@app.route('/api/patient/test')
@login_required
@patient_required
def api_patient_test():
    try:
        patient = current_user.patient_profile
        if not patient:
            return jsonify({'error': 'No patient profile'}), 404
        
        # Count appointments
        appointment_count = Appointment.query.filter_by(patient_id=patient.id).count()
        
        return jsonify({
            'patient_id': patient.id,
            'patient_name': patient.full_name,
            'appointment_count': appointment_count,
            'user_role': current_user.role,
            'username': current_user.username
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/patient/treatments')
@login_required
@patient_required
def api_patient_treatments():
    patient = current_user.patient_profile
    treatments = db.session.query(Treatment).join(Appointment).filter(
        Appointment.patient_id == patient.id
    ).order_by(Treatment.created_at.desc()).all()
    
    return jsonify([{
        'id': treatment.id,
        'diagnosis': treatment.diagnosis,
        'prescription': treatment.prescription,
        'notes': treatment.notes,
        'follow_up_date': treatment.follow_up_date.strftime('%Y-%m-%d') if treatment.follow_up_date else None,
        'created_at': treatment.created_at.strftime('%Y-%m-%d'),
        'appointment': {
            'doctor': {
                'full_name': treatment.appointment.doctor.full_name,
                'department': {
                    'name': treatment.appointment.doctor.department.name if treatment.appointment.doctor.department else None
                }
            },
            'appointment_date': treatment.appointment.appointment_date.strftime('%Y-%m-%d'),
            'appointment_time': treatment.appointment.appointment_time.strftime('%H:%M:%S')
        }
    } for treatment in treatments])

@app.route('/api/patient/profile')
@login_required
@patient_required
def api_patient_profile():
    patient = current_user.patient_profile
    return jsonify({
        'id': patient.id,
        'full_name': patient.full_name,
        'email': patient.user.email,
        'gender': patient.gender,
        'date_of_birth': patient.date_of_birth.strftime('%Y-%m-%d') if patient.date_of_birth else None,
        'blood_group': patient.blood_group,
        'phone': patient.phone,
        'address': patient.address,
        'emergency_contact': patient.emergency_contact,
        'medical_history': patient.medical_history,
        'first_name': patient.first_name,
        'last_name': patient.last_name
    })

@app.route('/api/patient/profile', methods=['PUT'])
@login_required
@patient_required
def api_update_patient_profile():
    patient = current_user.patient_profile
    data = request.get_json()
    
    patient.first_name = data.get('first_name', patient.first_name)
    patient.last_name = data.get('last_name', patient.last_name)
    patient.phone = data.get('phone', patient.phone)
    patient.address = data.get('address', patient.address)
    patient.emergency_contact = data.get('emergency_contact', patient.emergency_contact)
    patient.medical_history = data.get('medical_history', patient.medical_history)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Profile updated successfully'
    })

@app.route('/api/patient/change-password', methods=['POST'])
@login_required
@patient_required
def api_patient_change_password():
    data = request.get_json()
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    
    user = current_user
    
    if not user.check_password(current_password):
        return jsonify({'success': False, 'message': 'Current password is incorrect'}), 400
    
    user.set_password(new_password)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': 'Password changed successfully'
    })

@app.route('/api/patient/export-records', methods=['POST'])
@login_required
@patient_required
def api_patient_export_records(current_user):
    if current_user.role != 'patient':
        return jsonify({'message': 'Only patients can export their records'}), 403
    
    patient_id = current_user.patient_profile.id
    
    # Trigger Celery task for export
    from celery_tasks import export_patient_treatment_history
    task = export_patient_treatment_history.delay(patient_id)
    
    return jsonify({
        'success': True,
        'message': 'Export started. You will receive the file via email.',
        'task_id': task.id
    })


# Admin API Routes
@app.route('/api/admin/doctors', methods=['POST'])
@api_login_required
def api_add_doctor(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    data = request.get_json()
    
    # Create user account for doctor
    doctor_user = User(
        username=data.get('username'),
        email=data.get('email'),
        password_hash=generate_password_hash(data.get('password')),
        role='doctor'
    )
    db.session.add(doctor_user)
    db.session.commit()
    
    # Create doctor profile
    doctor = Doctor(
        user_id=doctor_user.id,
        department_id=data.get('department_id'),
        first_name=data.get('first_name'),
        last_name=data.get('last_name'),
        specialization=data.get('specialization'),
        phone=data.get('phone'),
        license_number=data.get('license_number'),
        years_of_experience=data.get('years_of_experience'),
        consultation_fee=data.get('consultation_fee')
    )
    db.session.add(doctor)
    db.session.commit()
    
    return jsonify({'success': True, 'doctor_id': doctor.id})

@app.route('/api/admin/doctors/<int:doctor_id>')
@api_login_required
def api_get_doctor(current_user, doctor_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    doctor = Doctor.query.get_or_404(doctor_id)
    return jsonify({
        'id': doctor.id,
        'first_name': doctor.first_name,
        'last_name': doctor.last_name,
        'department_id': doctor.department_id,
        'specialization': doctor.specialization,
        'phone': doctor.phone,
        'license_number': doctor.license_number,
        'years_of_experience': doctor.years_of_experience,
        'consultation_fee': doctor.consultation_fee,
        'is_available': doctor.is_available
    })

@app.route('/api/admin/doctors/<int:doctor_id>', methods=['PUT'])
@api_login_required
def api_update_doctor(current_user, doctor_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    doctor = Doctor.query.get_or_404(doctor_id)
    data = request.get_json()
    
    # Update doctor profile
    doctor.first_name = data.get('first_name', doctor.first_name)
    doctor.last_name = data.get('last_name', doctor.last_name)
    doctor.department_id = data.get('department_id', doctor.department_id)
    doctor.specialization = data.get('specialization', doctor.specialization)
    doctor.phone = data.get('phone', doctor.phone)
    doctor.years_of_experience = data.get('years_of_experience', doctor.years_of_experience)
    doctor.consultation_fee = data.get('consultation_fee', doctor.consultation_fee)
    
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/admin/doctors/<int:doctor_id>/toggle-availability', methods=['POST'])
@api_login_required
def api_toggle_doctor_availability(current_user, doctor_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.is_available = not doctor.is_available
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/admin/doctors/<int:doctor_id>/blacklist', methods=['POST'])
@api_login_required
def api_blacklist_doctor(current_user, doctor_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.is_available = False
    # You could add a blacklist flag to the model if needed
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/admin/departments', methods=['POST'])
@api_login_required
def api_add_department(current_user):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    data = request.get_json()
    
    department = Department(
        name=data.get('name'),
        description=data.get('description')
    )
    db.session.add(department)
    db.session.commit()
    
    return jsonify({'success': True, 'department_id': department.id})

@app.route('/api/admin/departments/<int:department_id>')
@api_login_required
def api_get_department(current_user, department_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    department = Department.query.get_or_404(department_id)
    return jsonify({
        'id': department.id,
        'name': department.name,
        'description': department.description,
        'created_at': department.created_at.isoformat()
    })

@app.route('/api/admin/departments/<int:department_id>', methods=['PUT'])
@api_login_required
def api_update_department(current_user, department_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    department = Department.query.get_or_404(department_id)
    data = request.get_json()
    
    department.name = data.get('name', department.name)
    department.description = data.get('description', department.description)
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/admin/departments/<int:department_id>', methods=['DELETE'])
@api_login_required
def api_delete_department(current_user, department_id):
    if current_user.role != 'admin':
        return jsonify({'message': 'Admin access required'}), 403
    
    department = Department.query.get_or_404(department_id)
    
    # Check if there are doctors in this department
    if department.doctors:
        return jsonify({'message': 'Cannot delete department with doctors'}), 400
    
    db.session.delete(department)
    db.session.commit()
    
    return jsonify({'success': True})

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(403)
def forbidden(error):
    return jsonify({'error': 'Forbidden'}), 403

# Fix the before_first_request issue (deprecated in Flask 2.3+)
def create_tables():
    with app.app_context():
        db.create_all()
        
        # Create admin user if not exists
        admin_user = User.query.filter_by(role='admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                email='admin@hospital.com',
                password_hash=generate_password_hash('admin123'),
                role='admin'
            )
            db.session.add(admin_user)
            db.session.commit()
            
            # Create some default departments
            departments = [
                Department(name='Cardiology', description='Heart and cardiovascular diseases'),
                Department(name='Neurology', description='Brain and nervous system disorders'),
                Department(name='Orthopedics', description='Bone and joint disorders'),
                Department(name='Pediatrics', description='Children healthcare'),
                Department(name='General Medicine', description='General health issues')
            ]
            for dept in departments:
                db.session.add(dept)
            db.session.commit()

if __name__ == '__main__':
    create_tables()
    app.run(debug=True)
