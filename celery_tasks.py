from celery import Celery
from app import app, mail, Message
from app import User, Patient, Doctor, Appointment, Treatment
from datetime import datetime, timedelta
import csv
import io
from flask_mail import Message

# Initialize Celery
celery = Celery(app.name, broker=app.config['CELERY_BROKER_URL'])
celery.conf.update(app.config)

@celery.task
def send_daily_reminders():
    """Send daily reminders to patients with appointments"""
    today = datetime.now().date()
    appointments_today = Appointment.query.filter_by(
        appointment_date=today,
        status='booked'
    ).all()
    
    for appointment in appointments_today:
        patient = appointment.patient
        doctor = appointment.doctor
        
        # Send email reminder
        msg = Message(
            'Appointment Reminder - Hospital Management System',
            sender=app.config['MAIL_USERNAME'],
            recipient_list=[patient.user.email]
        )
        msg.body = f"""
        Dear {patient.full_name},
        
        This is a reminder that you have an appointment scheduled for today:
        
        Doctor: {doctor.full_name}
        Specialization: {doctor.specialization}
        Time: {appointment.appointment_time}
        
        Please arrive 15 minutes before your scheduled time.
        
        Thank you,
        Hospital Management Team
        """
        
        try:
            mail.send(msg)
        except Exception as e:
            print(f"Failed to send email to {patient.user.email}: {e}")
    
    return f"Sent {len(appointments_today)} daily reminders"

@celery.task
def send_monthly_reports():
    """Send monthly activity reports to doctors"""
    last_month = datetime.now().date().replace(day=1) - timedelta(days=1)
    first_day_of_month = last_month.replace(day=1)
    
    doctors = Doctor.query.all()
    
    for doctor in doctors:
        # Get appointments for last month
        appointments = Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_date >= first_day_of_month,
            Appointment.appointment_date <= last_month
        ).all()
        
        # Generate HTML report
        html_content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .header {{ background-color: #f8f9fa; padding: 20px; }}
                .stats {{ display: flex; justify-content: space-around; margin: 20px 0; }}
                .stat-box {{ text-align: center; padding: 15px; border: 1px solid #ddd; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }}
                th {{ background-color: #f8f9fa; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Monthly Activity Report</h1>
                <h2>Dr. {doctor.full_name}</h2>
                <p>{first_day_of_month.strftime('%B %Y')}</p>
            </div>
            
            <div class="stats">
                <div class="stat-box">
                    <h3>{len(appointments)}</h3>
                    <p>Total Appointments</p>
                </div>
                <div class="stat-box">
                    <h3>{len([a for a in appointments if a.status == 'completed'])}</h3>
                    <p>Completed</p>
                </div>
                <div class="stat-box">
                    <h3>{len([a for a in appointments if a.status == 'cancelled'])}</h3>
                    <p>Cancelled</p>
                </div>
            </div>
            
            <h3>Appointment Details</h3>
            <table>
                <tr>
                    <th>Date</th>
                    <th>Patient</th>
                    <th>Time</th>
                    <th>Status</th>
                    <th>Diagnosis</th>
                </tr>
        """
        
        for appointment in appointments:
            diagnosis = appointment.treatment.diagnosis if appointment.treatment else "N/A"
            html_content += f"""
                <tr>
                    <td>{appointment.appointment_date}</td>
                    <td>{appointment.patient.full_name}</td>
                    <td>{appointment.appointment_time}</td>
                    <td>{appointment.status}</td>
                    <td>{diagnosis}</td>
                </tr>
            """
        
        html_content += """
            </table>
        </body>
        </html>
        """
        
        # Send email
        msg = Message(
            f'Monthly Activity Report - {first_day_of_month.strftime("%B %Y")}',
            sender=app.config['MAIL_USERNAME'],
            recipient_list=[doctor.user.email]
        )
        msg.html = html_content
        
        try:
            mail.send(msg)
        except Exception as e:
            print(f"Failed to send report to {doctor.user.email}: {e}")
    
    return f"Sent monthly reports to {len(doctors)} doctors"

@celery.task
def export_patient_treatment_history(patient_id):
    """Export patient treatment history as CSV"""
    patient = Patient.query.get(patient_id)
    if not patient:
        return "Patient not found"
    
    # Get all treatments for the patient
    appointments = Appointment.query.filter_by(patient_id=patient_id).all()
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'User ID', 'Username', 'Consulting Doctor', 'Appointment Date', 
        'Appointment Time', 'Diagnosis', 'Treatment', 'Prescription', 
        'Follow-up Date', 'Status'
    ])
    
    # Write data
    for appointment in appointments:
        treatment = appointment.treatment
        writer.writerow([
            patient.user.id,
            patient.user.username,
            appointment.doctor.full_name,
            appointment.appointment_date,
            appointment.appointment_time,
            treatment.diagnosis if treatment else 'N/A',
            treatment.notes if treatment else 'N/A',
            treatment.prescription if treatment else 'N/A',
            treatment.follow_up_date if treatment else 'N/A',
            appointment.status
        ])
    
    # Save CSV file (in a real app, you'd store this somewhere accessible)
    csv_content = output.getvalue()
    output.close()
    
    # Send email with CSV attachment
    msg = Message(
        'Your Treatment History Export',
        sender=app.config['MAIL_USERNAME'],
        recipient_list=[patient.user.email]
    )
    msg.body = """
    Dear Patient,
    
    Your treatment history has been exported and is attached to this email.
    
    Thank you,
    Hospital Management Team
    """
    
    # In a real implementation, you'd attach the CSV file here
    # msg.attach('treatment_history.csv', 'text/csv', csv_content)
    
    try:
        mail.send(msg)
        return f"Treatment history exported for patient {patient.full_name}"
    except Exception as e:
        return f"Failed to send export: {e}"

# Schedule periodic tasks
from celery.schedules import crontab

@celery.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    # Send daily reminders at 8 AM
    sender.add_periodic_task(
        crontab(hour=8, minute=0),
        send_daily_reminders.s(),
        name='send-daily-reminders'
    )
    
    # Send monthly reports on the 1st of each month at 9 AM
    sender.add_periodic_task(
        crontab(day_of_month=1, hour=9, minute=0),
        send_monthly_reports.s(),
        name='send-monthly-reports'
    )
