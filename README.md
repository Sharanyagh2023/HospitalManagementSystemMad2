# Hospital Management System V2

A comprehensive Hospital Management System built with Flask (backend) and VueJS (frontend), featuring role-based access control for Admins, Doctors, and Patients.

## Features

### Core Functionality
- **Role-based Authentication**: Admin, Doctor, and Patient roles with specific permissions
- **Appointment Management**: Book, cancel, and manage appointments with conflict prevention
- **Treatment Records**: Complete medical history and treatment tracking
- **Department Management**: Organize doctors by specializations
- **Real-time Notifications**: Email reminders and monthly reports

### Admin Features
- Dashboard with system statistics
- Doctor and patient management
- Appointment oversight
- Department management
- System monitoring

### Doctor Features
- Personal dashboard with appointment schedule
- Patient treatment management
- Availability settings
- Medical history access
- Diagnosis and prescription entry

### Patient Features
- Appointment booking and management
- Department and doctor browsing
- Treatment history access
- Profile management
- Export medical records

### Background Jobs
- **Daily Reminders**: Automated appointment reminders via email
- **Monthly Reports**: Doctor activity reports with statistics
- **CSV Export**: Patient treatment history export functionality

## Technology Stack

### Backend
- **Flask**: Web framework
- **SQLAlchemy**: ORM for database operations
- **SQLite**: Database (as specified)
- **Redis**: Caching and session management
- **Celery**: Background task processing
- **Flask-Login**: Session management
- **Flask-Mail**: Email functionality
- **JWT**: Token-based authentication

### Frontend
- **VueJS**: Progressive JavaScript framework
- **Bootstrap 5**: CSS framework (as specified)
- **Font Awesome**: Icons

### Infrastructure
- **Redis**: Caching and message broker
- **Celery**: Asynchronous task queue

## Installation

### Prerequisites
- Python 3.8+
- Node.js 14+
- Redis server
- Git

### Setup Instructions

1. **Clone the repository**
```bash
git clone <repository-url>
cd hospital-management-system
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install Python dependencies**
```bash
pip install -r requirements.txt
```

4. **Install Redis**
```bash
# Ubuntu/Debian
sudo apt-get install redis-server

# macOS
brew install redis

# Windows
# Download and install Redis from https://github.com/microsoftarchive/redis/releases
```

5. **Start Redis server**
```bash
redis-server
```

6. **Initialize the database**
```bash
python app.py
```
This will create the SQLite database and set up the admin user.

7. **Start Celery worker** (in a separate terminal)
```bash
celery -A celery_tasks worker --loglevel=info
```

8. **Start the Flask application** (in another terminal)
```bash
python app.py
```

### Default Credentials
- **Admin**: Username: `admin`, Password: `admin123`

## Configuration

### Environment Variables
Create a `.env` file in the root directory:

```env
SECRET_KEY=your-secret-key
DATABASE_URL=sqlite:///hospital_management.db
REDIS_URL=redis://localhost:6379/0
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
JWT_SECRET_KEY=your-jwt-secret
```

### Email Configuration
For email functionality, configure Gmail with an app password:
1. Enable 2-factor authentication on your Gmail account
2. Generate an app password
3. Use the app password in the `MAIL_PASSWORD` environment variable

## Project Structure

```
hospital-management-system/
|-- app.py                 # Main Flask application
|-- celery_tasks.py        # Celery background tasks
|-- config.py             # Configuration settings
|-- requirements.txt      # Python dependencies
|-- templates/            # Jinja2 templates
|   |-- base.html
|   |-- index.html
|   |-- login.html
|   |-- register.html
|   |-- admin/
|   |   |-- dashboard.html
|   |-- doctor/
|   |   |-- dashboard.html
|   |-- patient/
|   |   |-- dashboard.html
|-- static/              # Static files
|   |-- js/
|   |   |-- app.js       # VueJS application
|-- hospital_management.db  # SQLite database
```

## API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `GET /api/user/profile` - Get user profile

### Departments
- `GET /api/departments` - List all departments

### Doctors
- `GET /api/doctors` - List doctors (filter by department)

### Appointments
- `POST /api/appointments` - Create appointment
- `POST /api/appointments/{id}/cancel` - Cancel appointment
- `POST /api/appointments/{id}/complete` - Complete appointment
- `POST /api/appointments/{id}/treatment` - Add treatment

### Patient Operations
- `POST /api/patient/export-records` - Export treatment history

### Doctor Operations
- `POST /api/doctor/toggle-availability` - Toggle availability

### Admin Operations
- `POST /api/admin/doctors` - Add doctor
- `POST /api/admin/departments` - Add department

## Usage

### For Admins
1. Login with admin credentials
2. Access dashboard to view system statistics
3. Manage doctors and departments
4. Monitor appointments and system health

### For Doctors
1. Register through admin or get account created
2. View daily appointment schedule
3. Manage patient treatments
4. Set availability
5. Access patient medical history

### For Patients
1. Register on the platform
2. Browse departments and doctors
3. Book appointments
4. View treatment history
5. Export medical records

## Background Tasks

The system includes automated background tasks:

### Daily Reminders
- Runs at 8:00 AM daily
- Sends email reminders to patients with appointments
- Includes appointment details and timing

### Monthly Reports
- Runs on the 1st of each month at 9:00 AM
- Generates HTML reports for doctors
- Includes appointment statistics and treatment data

### CSV Export
- Triggered by patient request
- Exports complete treatment history
- Sends CSV file via email

## Security Features

- Role-based access control
- JWT token authentication
- Password hashing with bcrypt
- Session management
- Input validation and sanitization
- SQL injection prevention through SQLAlchemy ORM

## Performance Optimizations

- Redis caching for frequently accessed data
- Database query optimization
- Asynchronous task processing
- Efficient pagination

## Testing

Run tests with:
```bash
python -m pytest tests/
```

## Deployment

For production deployment:
1. Set environment variables
2. Use a production-grade WSGI server (Gunicorn)
3. Configure proper database
4. Set up Redis cluster
5. Configure Celery with proper broker
6. Enable SSL/TLS

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support and questions, please open an issue in the repository.

---

**Note**: This system is designed for educational and demonstration purposes. For production use, additional security measures and compliance considerations (HIPAA, GDPR) should be implemented.
