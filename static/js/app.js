// Vue.js Application for Hospital Management System
const { createApp } = Vue;

// Book Appointment Component
const BookAppointment = {
    template: `
        <div class="container-fluid">
            <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
                <h1 class="h2">Book Appointment</h1>
            </div>

            <div class="row">
                <div class="col-md-4">
                    <!-- Department Selection -->
                    <div class="card mb-3">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Select Department</h5>
                        </div>
                        <div class="card-body">
                            <div class="form-group">
                                <label for="department_select" class="form-label">Department</label>
                                <select class="form-control" id="department_select" v-model="selectedDepartment" @change="loadDoctors">
                                    <option value="">Select Department</option>
                                    <option v-for="dept in departments" :key="dept.id" :value="dept.id">{{ dept.name }}</option>
                                </select>
                            </div>
                        </div>
                    </div>

                    <!-- Doctor Selection -->
                    <div class="card mb-3">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Select Doctor</h5>
                        </div>
                        <div class="card-body">
                            <div class="form-group">
                                <label for="doctor_select" class="form-label">Doctor</label>
                                <select class="form-control" id="doctor_select" v-model="selectedDoctor" @change="loadAvailability" :disabled="!selectedDepartment">
                                    <option value="">Select Doctor</option>
                                    <option v-for="doctor in doctors" :key="doctor.id" :value="doctor.id">{{ doctor.name }} - {{ doctor.specialization }}</option>
                                </select>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-md-8">
                    <!-- Calendar View -->
                    <div class="card mb-3">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Available Dates</h5>
                        </div>
                        <div class="card-body">
                            <div id="availability_calendar">
                                <div v-if="!selectedDoctor" class="text-center text-muted">
                                    <i class="fas fa-calendar-alt fa-3x mb-3"></i>
                                    <p>Select a department and doctor to view available dates</p>
                                </div>
                                <div v-else-if="doctorAvailability.length === 0" class="text-center text-muted">
                                    <i class="fas fa-calendar-times fa-3x mb-3"></i>
                                    <p class="mb-3">This doctor hasn't set their availability for the next 5 days</p>
                                    <div class="alert alert-info">
                                        <i class="fas fa-info-circle"></i>
                                        <strong>Note:</strong> Doctors need to set their availability first before you can book appointments.
                                        Please check back later or contact the clinic for assistance.
                                    </div>
                                </div>
                                <div v-else class="calendar-container">
                                    <div v-for="day in doctorAvailability" :key="day.date" 
                                         class="date-card" 
                                         :class="{selected: selectedDate === day.date}"
                                         @click="selectDate(day)">
                                        <div class="date-day">{{ day.day_name }}</div>
                                        <div class="date-date">{{ formatDate(day.date) }}</div>
                                        <div class="date-slots">{{ day.time_slots.length }} slots available</div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Time Slots -->
                    <div class="card mb-3" v-if="selectedDate && timeSlots.length > 0">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Available Time Slots</h5>
                        </div>
                        <div class="card-body">
                            <div class="time-slot-grid">
                                <div v-for="time in timeSlots" :key="time" 
                                     class="time-slot" 
                                     :class="{selected: selectedTime === time}"
                                     @click="selectTime(time)">
                                    <div class="time">{{ time }}</div>
                                    <div class="status">Available</div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Appointment Form -->
                    <div class="card mb-3" v-if="selectedDoctor && selectedDate && selectedTime">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Appointment Details</h5>
                        </div>
                        <div class="card-body">
                            <form @submit.prevent="bookAppointment">
                                <input type="hidden" v-model="selectedDoctor">
                                <input type="hidden" v-model="selectedDate">
                                <input type="hidden" v-model="selectedTime">
                                
                                <div class="row">
                                    <div class="col-md-6">
                                        <div class="form-group mb-3">
                                            <label for="selected_doctor_name" class="form-label">Doctor</label>
                                            <input type="text" class="form-control" id="selected_doctor_name" readonly :value="selectedDoctorName">
                                        </div>
                                    </div>
                                    <div class="col-md-6">
                                        <div class="form-group mb-3">
                                            <label for="selected_datetime" class="form-label">Date & Time</label>
                                            <input type="text" class="form-control" id="selected_datetime" readonly :value="selectedDateTime">
                                        </div>
                                    </div>
                                </div>
                                
                                <div class="form-group mb-3">
                                    <label for="symptoms" class="form-label">Symptoms/Reason for Visit</label>
                                    <textarea class="form-control" id="symptoms" rows="3" v-model="reason" placeholder="Please describe your symptoms or reason for visit" required></textarea>
                                </div>
                                
                                <div class="d-flex gap-2">
                                    <button type="submit" class="btn btn-primary">
                                        <i class="fas fa-calendar-plus"></i> Book Appointment
                                    </button>
                                    <button type="button" class="btn btn-secondary" @click="resetSelection">
                                        <i class="fas fa-times"></i> Clear Selection
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `,
    data() {
        return {
            departments: [],
            doctors: [],
            doctorAvailability: [],
            selectedDepartment: '',
            selectedDoctor: '',
            selectedDate: '',
            selectedTime: '',
            timeSlots: [],
            reason: '',
            loading: false
        }
    },
    computed: {
        selectedDoctorName() {
            if (!this.selectedDoctor) return '';
            const doctor = this.doctors.find(d => d.id == this.selectedDoctor);
            return doctor ? doctor.name : '';
        },
        selectedDateTime() {
            if (!this.selectedDate || !this.selectedTime) return '';
            return `${this.formatDate(this.selectedDate)} at ${this.selectedTime}`;
        }
    },
    mounted() {
        this.loadDepartments();
    },
    methods: {
        async loadDepartments() {
            try {
                const response = await fetch('/api/departments');
                this.departments = await response.json();
            } catch (error) {
                console.error('Failed to load departments:', error);
            }
        },
        
        async loadDoctors() {
            if (!this.selectedDepartment) {
                this.doctors = [];
                return;
            }
            
            try {
                const response = await fetch(`/api/doctors?department_id=${this.selectedDepartment}`);
                this.doctors = await response.json();
                this.selectedDoctor = '';
                this.doctorAvailability = [];
                this.resetDateSelection();
            } catch (error) {
                console.error('Failed to load doctors:', error);
            }
        },
        
        async loadAvailability() {
            if (!this.selectedDoctor) {
                this.doctorAvailability = [];
                return;
            }
            
            try {
                const response = await fetch(`/api/doctors/${this.selectedDoctor}/availability`);
                const data = await response.json();
                this.doctorAvailability = data.availability || [];
                this.resetDateSelection();
            } catch (error) {
                console.error('Failed to load availability:', error);
                this.doctorAvailability = [];
            }
        },
        
        selectDate(day) {
            this.selectedDate = day.date;
            this.timeSlots = day.time_slots || [];
            this.selectedTime = '';
        },
        
        selectTime(time) {
            this.selectedTime = time;
        },
        
        resetDateSelection() {
            this.selectedDate = '';
            this.selectedTime = '';
            this.timeSlots = [];
        },
        
        resetSelection() {
            this.selectedDepartment = '';
            this.selectedDoctor = '';
            this.selectedDate = '';
            this.selectedTime = '';
            this.timeSlots = [];
            this.reason = '';
            this.doctors = [];
            this.doctorAvailability = [];
        },
        
        async bookAppointment() {
            if (!this.selectedDoctor || !this.selectedDate || !this.selectedTime || !this.reason) {
                alert('Please complete all selections');
                return;
            }
            
            try {
                this.loading = true;
                const response = await fetch('/api/appointments', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        doctor_id: this.selectedDoctor,
                        appointment_date: this.selectedDate,
                        appointment_time: this.selectedTime,
                        reason: this.reason
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    alert('Appointment booked successfully!');
                    this.$router.push('/patient/dashboard');
                } else {
                    alert('Error: ' + data.message);
                }
            } catch (error) {
                console.error('Error booking appointment:', error);
                alert('Error booking appointment');
            } finally {
                this.loading = false;
            }
        },
        
        formatDate(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', { 
                month: 'short', 
                day: 'numeric', 
                year: 'numeric' 
            });
        }
    }
};

// Appointments Management Component - Exact Replica of Original Template
const AppointmentsManagement = {
    template: `
        <div class="container-fluid">
            <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
                <h1 class="h2">My Appointments</h1>
                <div class="btn-toolbar mb-2 mb-md-0">
                    <div class="btn-group me-2">
                        <button type="button" class="btn btn-sm btn-primary" @click="showBookAppointmentModal">
                            <i class="fas fa-plus"></i> Book Appointment
                        </button>
                    </div>
                </div>
            </div>

            <!-- Search and Filter -->
            <div class="card mb-3">
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-3">
                            <input type="date" class="form-control" v-model="filterDate" placeholder="Filter by date">
                        </div>
                        <div class="col-md-3">
                            <select class="form-control" v-model="filterStatus">
                                <option value="">All Status</option>
                                <option value="booked">Booked</option>
                                <option value="completed">Completed</option>
                                <option value="cancelled">Cancelled</option>
                            </select>
                        </div>
                        <div class="col-md-3">
                            <select class="form-control" v-model="filterDoctor">
                                <option value="">All Doctors</option>
                                <option v-for="doctor in doctors" :key="doctor.id" :value="doctor.id">{{ doctor.full_name }} - {{ doctor.specialization }}</option>
                            </select>
                        </div>
                        <div class="col-md-3">
                            <button class="btn btn-primary" @click="filterAppointments">
                                <i class="fas fa-search"></i> Search
                            </button>
                            <button class="btn btn-secondary" @click="clearFilters">
                                <i class="fas fa-times"></i> Clear
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            
            <!-- Appointments Table -->
            <div class="card">
                <div class="card-body">
                    <div v-if="loading" class="text-center py-4">
                        <div class="spinner-border" role="status">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                    </div>
                    
                    <div v-else class="table-responsive">
                        <table class="table table-striped">
                            <thead>
                                <tr>
                                    <th>ID</th>
                                    <th>Doctor</th>
                                    <th>Department</th>
                                    <th>Date</th>
                                    <th>Time</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr v-for="(appointment, index) in filteredAppointments" :key="appointment.id">
                                    <td>{{ appointment.id }}</td>
                                    <td>{{ getDoctorName(appointment) }}</td>
                                    <td>{{ getDepartmentName(appointment) }}</td>
                                    <td>{{ formatDate(appointment.appointment_date) }}</td>
                                    <td>{{ formatTime(appointment.appointment_time) }}</td>
                                    <td>
                                        <span :class="'badge bg-' + getStatusBadgeClass(appointment.status)">
                                            {{ formatStatus(appointment.status) }}
                                        </span>
                                    </td>
                                    <td>
                                        <div class="btn-group" role="group">
                                            <button class="btn btn-sm btn-info" @click="viewAppointmentDetails(appointment.id)">
                                                <i class="fas fa-eye"></i>
                                            </button>
                                            <button v-if="appointment.status === 'booked'" class="btn btn-sm btn-warning" @click="rescheduleAppointment(appointment.id)">
                                                <i class="fas fa-calendar-alt"></i>
                                            </button>
                                            <button v-if="appointment.status === 'booked'" class="btn btn-sm btn-danger" @click="cancelAppointment(appointment.id)">
                                                <i class="fas fa-times"></i>
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    `,
    data() {
        return {
            appointments: [],
            doctors: [],
            departments: [],
            loading: false,
            error: null,
            filterDate: '',
            filterStatus: '',
            filterDoctor: ''
        }
    },
    computed: {
        filteredAppointments() {
            let filtered = this.appointments;
            
            if (this.filterDate) {
                filtered = filtered.filter(apt => apt.appointment_date === this.filterDate);
            }
            
            if (this.filterStatus) {
                filtered = filtered.filter(apt => apt.status === this.filterStatus);
            }
            
            if (this.filterDoctor) {
                filtered = filtered.filter(apt => apt.doctor?.full_name === this.filterDoctor);
            }
            
            return filtered;
        }
    },
    mounted() {
        this.loadAppointments();
        this.loadDoctors();
        this.loadDepartments();
    },
    methods: {
        async loadAppointments() {
            try {
                console.log('=== STARTING API CALL TO /api/patient/appointments ===');
                this.loading = true;
                this.error = null;
                
                const response = await fetch('/api/patient/appointments');
                console.log('=== API RESPONSE STATUS ===', response.status);
                console.log('=== API RESPONSE OK ===', response.ok);
                console.log('=== API RESPONSE HEADERS ===', response.headers);
                
                if (!response.ok) {
                    const errorText = await response.text();
                    console.log('=== API ERROR RESPONSE ===', errorText);
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                
                const data = await response.json();
                console.log('=== API DATA RECEIVED ===', data);
                console.log('=== API DATA TYPE ===', typeof data);
                console.log('=== API DATA LENGTH ===', data.length);
                
                this.appointments = data;
                console.log('=== APPOINTMENTS SET IN COMPONENT ===', this.appointments);
                
            } catch (error) {
                console.error('=== FAILED TO LOAD APPOINTMENTS ===', error);
                console.error('=== ERROR STACK ===', error.stack);
                this.error = error.message;
                this.appointments = [];
            } finally {
                this.loading = false;
                console.log('=== LOADING FINISHED ===');
            }
        },
        
        async loadDoctors() {
            try {
                const response = await fetch('/api/doctors');
                const data = await response.json();
                this.doctors = data;
            } catch (error) {
                console.error('Failed to load doctors:', error);
                // Extract doctors from appointments if API fails
                if (this.appointments.length > 0) {
                    const uniqueDoctors = {};
                    this.appointments.forEach(apt => {
                        if (apt.doctor && !uniqueDoctors[apt.doctor.full_name]) {
                            uniqueDoctors[apt.doctor.full_name] = {
                                id: apt.doctor.full_name,
                                full_name: apt.doctor.full_name,
                                specialization: apt.doctor.specialization
                            };
                        }
                    });
                    this.doctors = Object.values(uniqueDoctors);
                }
            }
        },
        
        async loadDepartments() {
            try {
                const response = await fetch('/api/departments');
                const data = await response.json();
                this.departments = data;
            } catch (error) {
                console.error('Failed to load departments:', error);
            }
        },
        
        showBookAppointmentModal() {
            this.$router.push('/patient/book-appointment');
        },
        
        filterAppointments() {
            // Filtering is handled by computed property
            console.log('Filtering appointments:', {
                date: this.filterDate,
                status: this.filterStatus,
                doctor: this.filterDoctor
            });
        },
        
        clearFilters() {
            this.filterDate = '';
            this.filterStatus = '';
            this.filterDoctor = '';
            this.filterAppointments();
        },
        
        viewAppointmentDetails(appointmentId) {
            // Find the appointment from the current data
            const appointment = this.appointments.find(apt => apt.id == appointmentId);
            
            if (!appointment) {
                alert('Appointment not found');
                return;
            }
            
            // Show appointment details using the data we already have
            const details = `Appointment Details:
ID: ${appointment.id}
Doctor: ${this.getDoctorName(appointment)}
Department: ${this.getDepartmentName(appointment)}
Date: ${this.formatDate(appointment.appointment_date)}
Time: ${this.formatTime(appointment.appointment_time)}
Status: ${this.formatStatus(appointment.status)}`;
            
            alert(details);
        },
        
        rescheduleAppointment(appointmentId) {
            // This would open a modal to reschedule the appointment
            alert('Reschedule functionality would be implemented here');
        },
        
        async cancelAppointment(appointmentId) {
            if (!confirm('Cancel this appointment?')) {
                return;
            }
            
            try {
                const response = await fetch(`/api/appointments/${appointmentId}/cancel`, {
                    method: 'POST'
                });
                
                const data = await response.json();
                
                if (data.success) {
                    alert('Appointment cancelled successfully!');
                    this.loadAppointments(); // Reload appointments
                } else {
                    alert('Error: ' + data.message);
                }
            } catch (error) {
                console.error('Failed to cancel appointment:', error);
                alert('Failed to cancel appointment');
            }
        },
        
        formatDate(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                day: 'numeric',
                month: 'short',
                year: 'numeric'
            });
        },
        
        formatTime(timeString) {
            const [hours, minutes] = timeString.split(':');
            const hour = parseInt(hours);
            const ampm = hour >= 12 ? 'PM' : 'AM';
            const formattedHour = hour % 12 || 12;
            return `${formattedHour}:${minutes} ${ampm}`;
        },
        
        getDoctorName(appointment) {
            if (!appointment) {
                return 'No Appointment';
            }
            
            // Debug: Log the appointment structure
            console.log('DEBUG: Appointment structure:', appointment);
            console.log('DEBUG: Appointment.doctor:', appointment.doctor);
            
            if (!appointment.doctor) {
                return 'Unknown Doctor';
            }
            
            // Try different possible field names
            const doctor = appointment.doctor;
            console.log('DEBUG: Doctor object:', doctor);
            console.log('DEBUG: Doctor.full_name:', doctor.full_name);
            console.log('DEBUG: Doctor.name:', doctor.name);
            
            return doctor.full_name || doctor.name || 'Unknown Doctor';
        },
        
        getDepartmentName(appointment) {
            if (!appointment || !appointment.doctor) {
                return 'N/A';
            }
            
            const doctor = appointment.doctor;
            console.log('DEBUG: Doctor.department:', doctor.department);
            
            if (!doctor.department) {
                return 'N/A';
            }
            
            const department = doctor.department;
            console.log('DEBUG: Department object:', department);
            console.log('DEBUG: Department.name:', department.name);
            
            return department.name || 'N/A';
        },
        
        formatStatus(status) {
            if (!status) return 'Unknown';
            return status.charAt(0).toUpperCase() + status.slice(1);
        },
        
        testApiCall() {
            console.log('=== MANUAL API TEST STARTED ===');
            fetch('/api/patient/appointments')
                .then(response => {
                    console.log('=== MANUAL TEST RESPONSE STATUS ===', response.status);
                    console.log('=== MANUAL TEST RESPONSE OK ===', response.ok);
                    return response.text();
                })
                .then(text => {
                    console.log('=== MANUAL TEST RESPONSE TEXT ===', text);
                    try {
                        const json = JSON.parse(text);
                        console.log('=== MANUAL TEST PARSED JSON ===', json);
                    } catch (e) {
                        console.log('=== MANUAL TEST NOT JSON ===', text);
                    }
                })
                .catch(error => {
                    console.error('=== MANUAL TEST ERROR ===', error);
                });
        },
        
        getStatusBadgeClass(status) {
            switch (status) {
                case 'completed':
                    return 'success';
                case 'booked':
                    return 'warning';
                case 'cancelled':
                    return 'danger';
                default:
                    return 'secondary';
            }
        }
    }
};

// Treatment History Component
const TreatmentHistory = {
    template: `
        <div class="container-fluid">
            <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
                <h1 class="h2">Treatment History</h1>
                <div class="btn-toolbar mb-2 mb-md-0">
                    <div class="btn-group me-2">
                        <button class="btn btn-sm btn-outline-secondary" @click="exportHistory">
                            <i class="fas fa-download"></i> Export
                        </button>
                        <button class="btn btn-sm btn-outline-secondary" @click="printHistory">
                            <i class="fas fa-print"></i> Print
                        </button>
                    </div>
                </div>
            </div>

            <!-- Treatment Statistics -->
            <div class="row mb-4">
                <div class="col-md-3">
                    <div class="card bg-primary text-white">
                        <div class="card-body">
                            <div class="d-flex justify-content-between">
                                <div>
                                    <h4 class="card-title">{{ treatments.length }}</h4>
                                    <p class="card-text">Total Treatments</p>
                                </div>
                                <div class="align-self-center">
                                    <i class="fas fa-file-medical fa-2x"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card bg-success text-white">
                        <div class="card-body">
                            <div class="d-flex justify-content-between">
                                <div>
                                    <h4 class="card-title">{{ uniqueDoctors }}</h4>
                                    <p class="card-text">Different Doctors</p>
                                </div>
                                <div class="align-self-center">
                                    <i class="fas fa-user-md fa-2x"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card bg-info text-white">
                        <div class="card-body">
                            <div class="d-flex justify-content-between">
                                <div>
                                    <h4 class="card-title">{{ uniqueDepartments }}</h4>
                                    <p class="card-text">Departments</p>
                                </div>
                                <div class="align-self-center">
                                    <i class="fas fa-hospital fa-2x"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="card bg-warning text-white">
                        <div class="card-body">
                            <div class="d-flex justify-content-between">
                                <div>
                                    <h4 class="card-title">{{ pendingFollowUps }}</h4>
                                    <p class="card-text">Pending Follow-ups</p>
                                </div>
                                <div class="align-self-center">
                                    <i class="fas fa-calendar-check fa-2x"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Treatments List -->
            <div class="card">
                <div class="card-header">
                    <h5 class="card-title mb-0">Treatment Records</h5>
                </div>
                <div class="card-body">
                    <div v-if="loading" class="text-center py-4">
                        <div class="spinner-border" role="status">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                    </div>
                    
                    <div v-else-if="treatments.length === 0" class="text-center py-4">
                        <i class="fas fa-file-medical fa-3x mb-3 text-muted"></i>
                        <h5 class="text-muted">No treatment history found</h5>
                    </div>
                    
                    <div v-else>
                        <div class="timeline">
                            <div v-for="treatment in treatments" :key="treatment.id" class="timeline-item">
                                <div class="card mb-3">
                                    <div class="card-header d-flex justify-content-between align-items-center">
                                        <div>
                                            <h6 class="mb-0">
                                                <i class="fas fa-user-md me-2"></i>
                                                {{ treatment.appointment.doctor.full_name }}
                                            </h6>
                                            <small class="text-muted">{{ treatment.appointment.doctor.department ? treatment.appointment.doctor.department.name : 'N/A' }}</small>
                                        </div>
                                        <div class="text-end">
                                            <small class="text-muted">{{ formatDate(treatment.created_at) }}</small>
                                        </div>
                                    </div>
                                    <div class="card-body">
                                        <div class="row">
                                            <div class="col-md-8">
                                                <div class="mb-3">
                                                    <h6 class="text-primary">
                                                        <i class="fas fa-stethoscope me-2"></i>Diagnosis
                                                    </h6>
                                                    <p class="mb-2">{{ treatment.diagnosis }}</p>
                                                </div>
                                                
                                                <div class="mb-3" v-if="treatment.prescription">
                                                    <h6 class="text-success">
                                                        <i class="fas fa-prescription me-2"></i>Prescription
                                                    </h6>
                                                    <div class="bg-light p-2 rounded">
                                                        <pre class="mb-0 small">{{ treatment.prescription }}</pre>
                                                    </div>
                                                </div>
                                                
                                                <div class="mb-3" v-if="treatment.notes">
                                                    <h6 class="text-info">
                                                        <i class="fas fa-notes-medical me-2"></i>Notes
                                                    </h6>
                                                    <p class="mb-0 text-muted">{{ treatment.notes }}</p>
                                                </div>
                                                
                                                <div v-if="treatment.follow_up_date">
                                                    <span class="badge bg-warning">
                                                        <i class="fas fa-calendar-check me-1"></i>
                                                        Follow-up: {{ formatDate(treatment.follow_up_date) }}
                                                    </span>
                                                </div>
                                            </div>
                                            <div class="col-md-4">
                                                <div class="card bg-light">
                                                    <div class="card-body">
                                                        <h6 class="card-title">Appointment Details</h6>
                                                        <div class="small text-muted">
                                                            <div class="mb-1">
                                                                <i class="fas fa-calendar me-2"></i>
                                                                {{ formatDate(treatment.appointment.appointment_date) }}
                                                            </div>
                                                            <div class="mb-1">
                                                                <i class="fas fa-clock me-2"></i>
                                                                {{ formatTime(treatment.appointment.appointment_time) }}
                                                            </div>
                                                            <div>
                                                                <i class="fas fa-hashtag me-2"></i>
                                                                ID: {{ treatment.id }}
                                                            </div>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `,
    data() {
        return {
            treatments: [],
            loading: false
        }
    },
    computed: {
        uniqueDoctors() {
            const doctors = new Set(this.treatments.map(t => t.appointment.doctor.full_name));
            return doctors.size;
        },
        uniqueDepartments() {
            const departments = new Set(this.treatments.map(t => t.appointment.doctor.department ? t.appointment.doctor.department.name : 'N/A'));
            return departments.size;
        },
        pendingFollowUps() {
            const today = new Date();
            return this.treatments.filter(t => {
                if (!t.follow_up_date) return false;
                return new Date(t.follow_up_date) >= today;
            }).length;
        }
    },
    mounted() {
        this.loadTreatments();
    },
    methods: {
        async loadTreatments() {
            try {
                this.loading = true;
                const response = await fetch('/api/patient/treatments');
                this.treatments = await response.json();
            } catch (error) {
                console.error('Failed to load treatments:', error);
            } finally {
                this.loading = false;
            }
        },
        
        exportHistory() {
            const data = {
                treatments: this.treatments.map(t => ({
                    doctor: t.appointment.doctor.full_name,
                    department: t.appointment.doctor.department ? t.appointment.doctor.department.name : 'N/A',
                    date: t.appointment.appointment_date,
                    diagnosis: t.diagnosis,
                    prescription: t.prescription,
                    notes: t.notes,
                    follow_up_date: t.follow_up_date
                })),
                export_date: new Date().toISOString()
            };
            
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'treatment_history_' + new Date().toISOString().split('T')[0] + '.json';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
        },
        
        printHistory() {
            window.print();
        },
        
        formatDate(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
        },
        
        formatTime(timeString) {
            const [hours, minutes] = timeString.split(':');
            const hour = parseInt(hours);
            const ampm = hour >= 12 ? 'PM' : 'AM';
            const formattedHour = hour % 12 || 12;
            return `${formattedHour}:${minutes} ${ampm}`;
        }
    }
};

// Patient Profile Component
const PatientProfile = {
    template: `
        <div class="container-fluid">
            <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
                <h1 class="h2">My Profile</h1>
            </div>

            <div class="row">
                <div class="col-md-4">
                    <!-- Profile Card -->
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Profile Information</h5>
                        </div>
                        <div class="card-body text-center">
                            <div class="mb-3">
                                <i class="fas fa-user-circle fa-5x text-primary"></i>
                            </div>
                            <h4>{{ profile.full_name }}</h4>
                            <p class="text-muted">{{ profile.email }}</p>
                            <div class="mt-3">
                                <span class="badge bg-primary">{{ profile.gender }}</span>
                                <span class="badge bg-info">{{ profile.blood_group }}</span>
                            </div>
                        </div>
                    </div>

                    <!-- Quick Actions -->
                    <div class="card mt-3">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Quick Actions</h5>
                        </div>
                        <div class="card-body">
                            <div class="d-grid gap-2">
                                <button class="btn btn-primary" @click="editProfile">
                                    <i class="fas fa-edit"></i> Edit Profile
                                </button>
                                <button class="btn btn-success" @click="changePassword">
                                    <i class="fas fa-key"></i> Change Password
                                </button>
                                <button class="btn btn-info" @click="exportRecords">
                                    <i class="fas fa-download"></i> Export Records
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-md-8">
                    <!-- Personal Information -->
                    <div class="card mb-3">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Personal Information</h5>
                        </div>
                        <div class="card-body">
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="mb-3">
                                        <label class="form-label">Full Name</label>
                                        <p class="form-control-plaintext">{{ profile.full_name }}</p>
                                    </div>
                                    <div class="mb-3">
                                        <label class="form-label">Gender</label>
                                        <p class="form-control-plaintext">{{ profile.gender }}</p>
                                    </div>
                                    <div class="mb-3">
                                        <label class="form-label">Date of Birth</label>
                                        <p class="form-control-plaintext">{{ formatDate(profile.date_of_birth) }}</p>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="mb-3">
                                        <label class="form-label">Blood Group</label>
                                        <p class="form-control-plaintext">{{ profile.blood_group }}</p>
                                    </div>
                                    <div class="mb-3">
                                        <label class="form-label">Phone</label>
                                        <p class="form-control-plaintext">{{ profile.phone }}</p>
                                    </div>
                                    <div class="mb-3">
                                        <label class="form-label">Email</label>
                                        <p class="form-control-plaintext">{{ profile.email }}</p>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Contact Information -->
                    <div class="card mb-3">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Contact Information</h5>
                        </div>
                        <div class="card-body">
                            <div class="mb-3">
                                <label class="form-label">Address</label>
                                <p class="form-control-plaintext">{{ profile.address || 'Not provided' }}</p>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Emergency Contact</label>
                                <p class="form-control-plaintext">{{ profile.emergency_contact || 'Not provided' }}</p>
                            </div>
                        </div>
                    </div>

                    <!-- Medical Information -->
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Medical Information</h5>
                        </div>
                        <div class="card-body">
                            <div class="mb-3">
                                <label class="form-label">Medical History</label>
                                <p class="form-control-plaintext">{{ profile.medical_history || 'No medical history recorded' }}</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Edit Profile Modal -->
        <div class="modal fade" id="editProfileModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Edit Profile</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <form @submit.prevent="updateProfile">
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="mb-3">
                                        <label class="form-label">First Name</label>
                                        <input type="text" class="form-control" v-model="editForm.first_name" required>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="mb-3">
                                        <label class="form-label">Last Name</label>
                                        <input type="text" class="form-control" v-model="editForm.last_name" required>
                                    </div>
                                </div>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Phone</label>
                                <input type="tel" class="form-control" v-model="editForm.phone">
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Address</label>
                                <textarea class="form-control" v-model="editForm.address" rows="2"></textarea>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Emergency Contact</label>
                                <input type="text" class="form-control" v-model="editForm.emergency_contact">
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Medical History</label>
                                <textarea class="form-control" v-model="editForm.medical_history" rows="3"></textarea>
                            </div>
                            <div class="modal-footer">
                                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                                <button type="submit" class="btn btn-primary">Save Changes</button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        </div>

        <!-- Change Password Modal -->
        <div class="modal fade" id="changePasswordModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Change Password</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <form @submit.prevent="updatePassword">
                            <div class="mb-3">
                                <label class="form-label">Current Password</label>
                                <input type="password" class="form-control" v-model="passwordForm.current_password" required>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">New Password</label>
                                <input type="password" class="form-control" v-model="passwordForm.new_password" required>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Confirm New Password</label>
                                <input type="password" class="form-control" v-model="passwordForm.confirm_password" required>
                            </div>
                            <div class="modal-footer">
                                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                                <button type="submit" class="btn btn-primary">Change Password</button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    `,
    data() {
        return {
            profile: {},
            editForm: {},
            passwordForm: {
                current_password: '',
                new_password: '',
                confirm_password: ''
            },
            loading: false
        }
    },
    mounted() {
        this.loadProfile();
    },
    methods: {
        async loadProfile() {
            try {
                this.loading = true;
                const response = await fetch('/api/patient/profile');
                this.profile = await response.json();
                this.editForm = { ...this.profile };
            } catch (error) {
                console.error('Failed to load profile:', error);
            } finally {
                this.loading = false;
            }
        },
        
        editProfile() {
            const modal = new bootstrap.Modal(document.getElementById('editProfileModal'));
            modal.show();
        },
        
        async updateProfile() {
            try {
                const response = await fetch('/api/patient/profile', {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(this.editForm)
                });
                
                if (response.ok) {
                    alert('Profile updated successfully!');
                    this.loadProfile();
                    bootstrap.Modal.getInstance(document.getElementById('editProfileModal')).hide();
                } else {
                    const data = await response.json();
                    alert('Error: ' + data.message);
                }
            } catch (error) {
                alert('Failed to update profile');
            }
        },
        
        changePassword() {
            const modal = new bootstrap.Modal(document.getElementById('changePasswordModal'));
            modal.show();
        },
        
        async updatePassword() {
            if (this.passwordForm.new_password !== this.passwordForm.confirm_password) {
                alert('New passwords do not match!');
                return;
            }
            
            try {
                const response = await fetch('/api/patient/change-password', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        current_password: this.passwordForm.current_password,
                        new_password: this.passwordForm.new_password
                    })
                });
                
                if (response.ok) {
                    alert('Password changed successfully!');
                    this.passwordForm = {
                        current_password: '',
                        new_password: '',
                        confirm_password: ''
                    };
                    bootstrap.Modal.getInstance(document.getElementById('changePasswordModal')).hide();
                } else {
                    const data = await response.json();
                    alert('Error: ' + data.message);
                }
            } catch (error) {
                alert('Failed to change password');
            }
        },
        
        exportRecords() {
            if (confirm('Do you want to export your complete medical records? You will receive them via email.')) {
                fetch('/api/patient/export-records', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        alert('Your medical records will be sent to your email shortly.');
                    } else {
                        alert('Error: ' + data.message);
                    }
                });
            }
        },
        
        formatDate(dateString) {
            if (!dateString) return 'Not provided';
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        }
    }
};

// Patient Dashboard Component
const PatientDashboard = {
    template: `
        <div class="container-fluid">
            <div class="d-flex justify-content-between flex-wrap flex-md-nowrap align-items-center pt-3 pb-2 mb-3 border-bottom">
                <h1 class="h2">Patient Dashboard</h1>
                <div class="btn-toolbar mb-2 mb-md-0">
                    <div class="btn-group me-2">
                        <button type="button" class="btn btn-sm btn-outline-secondary" @click="exportPatientData">
                            <i class="fas fa-download"></i> Export
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-secondary" @click="printPatientDashboard">
                            <i class="fas fa-print"></i> Print
                        </button>
                    </div>
                </div>
            </div>

            <!-- Statistics Cards -->
            <div class="row mb-4">
                <div class="col-xl-3 col-md-6 mb-4">
                    <div class="card border-left-primary shadow h-100 py-2">
                        <div class="card-body">
                            <div class="row no-gutters align-items-center">
                                <div class="col mr-2">
                                    <div class="text-xs font-weight-bold text-primary text-uppercase mb-1">Total Appointments</div>
                                    <div class="h5 mb-0 font-weight-bold text-gray-800">{{ dashboardData.total_appointments }}</div>
                                </div>
                                <div class="col-auto">
                                    <i class="fas fa-calendar-check fa-2x text-gray-300"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-xl-3 col-md-6 mb-4">
                    <div class="card border-left-success shadow h-100 py-2">
                        <div class="card-body">
                            <div class="row no-gutters align-items-center">
                                <div class="col mr-2">
                                    <div class="text-xs font-weight-bold text-success text-uppercase mb-1">Completed Appointments</div>
                                    <div class="h5 mb-0 font-weight-bold text-gray-800">{{ dashboardData.completed_appointments.length }}</div>
                                </div>
                                <div class="col-auto">
                                    <i class="fas fa-check-circle fa-2x text-gray-300"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-xl-3 col-md-6 mb-4">
                    <div class="card border-left-info shadow h-100 py-2">
                        <div class="card-body">
                            <div class="row no-gutters align-items-center">
                                <div class="col mr-2">
                                    <div class="text-xs font-weight-bold text-info text-uppercase mb-1">Total Treatments</div>
                                    <div class="h5 mb-0 font-weight-bold text-gray-800">{{ dashboardData.total_treatments }}</div>
                                </div>
                                <div class="col-auto">
                                    <i class="fas fa-file-medical fa-2x text-gray-300"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-xl-3 col-md-6 mb-4">
                    <div class="card border-left-warning shadow h-100 py-2">
                        <div class="card-body">
                            <div class="row no-gutters align-items-center">
                                <div class="col mr-2">
                                    <div class="text-xs font-weight-bold text-warning text-uppercase mb-1">Upcoming Appointments</div>
                                    <div class="h5 mb-0 font-weight-bold text-gray-800">{{ dashboardData.upcoming_appointments.length }}</div>
                                </div>
                                <div class="col-auto">
                                    <i class="fas fa-calendar-plus fa-2x text-gray-300"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Departments and Quick Actions -->
            <div class="row mb-4">
                <div class="col-md-8">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Available Departments</h5>
                        </div>
                        <div class="card-body">
                            <div class="row">
                                <template v-if="dashboardData.departments && dashboardData.departments.length > 0">
                                    <div v-for="dept in dashboardData.departments" :key="dept.id" class="col-md-4 mb-3">
                                        <div class="card department-card h-100" @click="selectDepartment(dept.id)">
                                            <div class="card-body text-center">
                                                <i class="fas fa-hospital fa-2x mb-2 text-primary"></i>
                                                <h6 class="card-title">{{ dept.name }}</h6>
                                                <p class="card-text small text-muted">{{ dept.description.substring(0, 50) }}{{ dept.description.length > 50 ? '...' : '' }}</p>
                                            </div>
                                        </div>
                                    </div>
                                </template>
                                <template v-else>
                                    <div class="col-12 text-center">
                                        <p class="text-muted">No departments available</p>
                                    </div>
                                </template>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-md-4">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Quick Actions</h5>
                        </div>
                        <div class="card-body">
                            <div class="d-grid gap-2">
                                <a href="/patient/book-appointment" class="btn btn-primary w-100">
                                    <i class="fas fa-calendar-plus"></i> Book Appointment
                                </a>
                                <a href="/patient/appointments" class="btn btn-info w-100">
                                    <i class="fas fa-calendar-check"></i> My Appointments
                                </a>
                                <a href="/patient/treatment-history" class="btn btn-success w-100">
                                    <i class="fas fa-file-medical"></i> Treatment History
                                </a>
                                <a href="/patient/profile" class="btn btn-warning w-100">
                                    <i class="fas fa-user"></i> Update Profile
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Upcoming Appointments -->
            <div class="row">
                <div class="col-md-8">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Upcoming Appointments</h5>
                            <a href="/patient/appointments" class="btn btn-sm btn-outline-secondary">View All</a>
                        </div>
                        <div class="card-body">
                            <div class="table-responsive">
                                <table class="table table-striped">
                                    <thead>
                                        <tr>
                                            <th>Doctor</th>
                                            <th>Department</th>
                                            <th>Date</th>
                                            <th>Time</th>
                                            <th>Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <template v-if="dashboardData.upcoming_appointments && dashboardData.upcoming_appointments.length > 0">
                                            <tr v-for="appointment in dashboardData.upcoming_appointments.slice(0, 5)" :key="appointment.id">
                                                <td>{{ appointment.doctor.full_name }}</td>
                                                <td>{{ appointment.doctor.department ? appointment.doctor.department.name : 'N/A' }}</td>
                                                <td>{{ formatDate(appointment.appointment_date) }}</td>
                                                <td>{{ formatTime(appointment.appointment_time) }}</td>
                                                <td>
                                                    <div class="btn-group" role="group">
                                                        <button class="btn btn-sm btn-info" @click="viewAppointment(appointment.id)">
                                                            <i class="fas fa-eye"></i>
                                                        </button>
                                                        <button class="btn btn-sm btn-warning" @click="cancelAppointment(appointment.id)">
                                                            <i class="fas fa-times"></i>
                                                        </button>
                                                    </div>
                                                </td>
                                            </tr>
                                        </template>
                                        <tr v-else>
                                            <td colspan="5" class="text-center">No upcoming appointments</td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-md-4">
                    <div class="card">
                        <div class="card-header">
                            <h5 class="card-title mb-0">Recent Treatments</h5>
                            <a href="/patient/treatment-history" class="btn btn-sm btn-outline-secondary">View All</a>
                        </div>
                        <div class="card-body">
                            <div class="list-group list-group-flush">
                                <template v-if="dashboardData.recent_treatments && dashboardData.recent_treatments.length > 0">
                                    <div v-for="treatment in dashboardData.recent_treatments.slice(0, 3)" :key="treatment.id" class="list-group-item">
                                        <div class="d-flex justify-content-between align-items-start">
                                            <div>
                                                <h6 class="mb-1">{{ treatment.appointment.doctor.full_name }}</h6>
                                                <p class="mb-1 small text-muted">{{ treatment.diagnosis.substring(0, 50) }}{{ treatment.diagnosis.length > 50 ? '...' : '' }}</p>
                                                <small class="text-muted">{{ formatDate(treatment.created_at) }}</small>
                                            </div>
                                            <span class="badge bg-info">Completed</span>
                                        </div>
                                    </div>
                                </template>
                                <div v-else class="list-group-item text-center text-muted">
                                    No treatments found
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `,
    data() {
        return {
            dashboardData: {
                total_appointments: 0,
                completed_appointments: [],
                total_treatments: 0,
                upcoming_appointments: [],
                recent_treatments: [],
                departments: []
            },
            loading: false
        }
    },
    mounted() {
        this.loadDashboardData();
    },
    methods: {
        async loadDashboardData() {
            try {
                this.loading = true;
                const response = await fetch('/api/patient/dashboard', {
                    headers: {
                        'Content-Type': 'application/json'
                    }
                });
                
                if (response.ok) {
                    const data = await response.json();
                    this.dashboardData = data;
                } else {
                    console.error('Failed to load dashboard data:', response.status);
                }
            } catch (error) {
                console.error('Failed to load dashboard data:', error);
            } finally {
                this.loading = false;
            }
        },
        
        selectDepartment(departmentId) {
            window.location.href = `/patient/book-appointment?department=${departmentId}`;
        },
        
        viewAppointment(appointmentId) {
            alert(`View appointment details for appointment ID: ${appointmentId}`);
        },
        
        exportPatientData() {
            const data = {
                total_appointments: this.dashboardData.total_appointments,
                completed_appointments: this.dashboardData.completed_appointments.length,
                upcoming_appointments: this.dashboardData.upcoming_appointments.length,
                export_date: new Date().toISOString()
            };
            
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'patient_dashboard_export_' + new Date().toISOString().split('T')[0] + '.json';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
        },
        
        printPatientDashboard() {
            window.print();
        },
        
        formatDate(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
        },
        
        formatTime(timeString) {
            const [hours, minutes] = timeString.split(':');
            const hour = parseInt(hours);
            const ampm = hour >= 12 ? 'PM' : 'AM';
            const formattedHour = hour % 12 || 12;
            return `${formattedHour}:${minutes} ${ampm}`;
        }
    }
};

// Vue Router Setup
const routes = [
    { path: '/patient/dashboard', component: PatientDashboard },
    { path: '/patient/book-appointment', component: BookAppointment },
    { path: '/patient/appointments', component: AppointmentsManagement },
    { path: '/patient/treatment-history', component: TreatmentHistory },
    { path: '/patient/profile', component: PatientProfile }
];

const router = VueRouter.createRouter({
    history: VueRouter.createWebHistory(),
    routes
});

createApp({
    data() {
        return {
            user: null,
            departments: [],
            doctors: [],
            appointments: [],
            loading: false,
            error: null,
            currentView: 'dashboard'
        }
    },
    components: {
        'patient-dashboard': PatientDashboard,
        'book-appointment': BookAppointment,
        'appointments-management': AppointmentsManagement,
        'treatment-history': TreatmentHistory,
        'patient-profile': PatientProfile
    },
    async mounted() {
        // Try to get user info first
        await this.getUserInfo();
        await this.loadDepartments();
    },
    provide() {
        return {
            departments: this.departments,
            user: this.user
        }
    },
    methods: {
        async login(username, password) {
            try {
                this.loading = true;
                const response = await fetch('/api/auth/login', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ username, password })
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    this.token = data.token;
                    this.user = data.user;
                    localStorage.setItem('token', this.token);
                    window.location.href = this.getDashboardUrl();
                } else {
                    this.error = data.message;
                }
            } catch (error) {
                this.error = 'Login failed. Please try again.';
            } finally {
                this.loading = false;
            }
        },
        
        async getUserInfo() {
            try {
                const response = await fetch('/api/user/profile', {
                    headers: {
                        'Content-Type': 'application/json'
                    }
                });
                
                if (response.ok) {
                    const data = await response.json();
                    this.user = data;
                } else {
                    this.logout();
                }
            } catch (error) {
                console.error('Failed to get user info:', error);
                this.logout();
            }
        },
        
        async loadDepartments() {
            try {
                const response = await fetch('/api/departments');
                const data = await response.json();
                this.departments = data;
            } catch (error) {
                console.error('Failed to load departments:', error);
            }
        },
        
        async loadDoctors(departmentId = null) {
            try {
                let url = '/api/doctors';
                if (departmentId) {
                    url += `?department_id=${departmentId}`;
                }
                
                const response = await fetch(url);
                const data = await response.json();
                this.doctors = data;
            } catch (error) {
                console.error('Failed to load doctors:', error);
            }
        },
        
        async bookAppointment(appointmentData) {
            try {
                this.loading = true;
                const response = await fetch('/api/appointments', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${this.token}`
                    },
                    body: JSON.stringify(appointmentData)
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    alert('Appointment booked successfully!');
                    this.loadAppointments();
                } else {
                    this.error = data.message;
                }
            } catch (error) {
                this.error = 'Failed to book appointment';
            } finally {
                this.loading = false;
            }
        },
        
        async cancelAppointment(appointmentId) {
            if (!confirm('Are you sure you want to cancel this appointment?')) {
                return;
            }
            
            try {
                const response = await fetch(`/api/appointments/${appointmentId}/cancel`, {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${this.token}`
                    }
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    alert('Appointment cancelled successfully!');
                    location.reload();
                } else {
                    this.error = data.message;
                }
            } catch (error) {
                this.error = 'Failed to cancel appointment';
            }
        },
        
        async exportRecords() {
            try {
                this.loading = true;
                const response = await fetch('/api/patient/export-records', {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${this.token}`
                    }
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    alert('Your treatment history will be sent to your email shortly.');
                } else {
                    this.error = data.message;
                }
            } catch (error) {
                this.error = 'Failed to export records';
            } finally {
                this.loading = false;
            }
        },
        
        logout() {
            this.user = null;
            window.location.href = '/logout';
        },
        
        exportRecords() {
            if (confirm('Do you want to export your complete medical records? You will receive them via email.')) {
                fetch('/api/patient/export-records', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        alert('Your medical records will be sent to your email shortly.');
                    } else {
                        alert('Error: ' + data.message);
                    }
                });
            }
        },
        
        getDashboardUrl() {
            if (!this.user) return '/';
            
            switch (this.user.role) {
                case 'admin':
                    return '/admin/dashboard';
                case 'doctor':
                    return '/doctor/dashboard';
                case 'patient':
                    return '/patient/dashboard';
                default:
                    return '/';
            }
        },
        
        formatDate(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
        },
        
        formatTime(timeString) {
            const [hours, minutes] = timeString.split(':');
            const hour = parseInt(hours);
            const ampm = hour >= 12 ? 'PM' : 'AM';
            const formattedHour = hour % 12 || 12;
            return `${formattedHour}:${minutes} ${ampm}`;
        },
        
        getStatusBadgeClass(status) {
            switch (status) {
                case 'completed':
                    return 'bg-success';
                case 'booked':
                    return 'bg-warning';
                case 'cancelled':
                    return 'bg-danger';
                default:
                    return 'bg-secondary';
            }
        }
    }
}).use(router).mount('#app');
