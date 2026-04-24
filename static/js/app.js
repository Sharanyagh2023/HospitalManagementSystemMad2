// Vue.js Application for Hospital Management System
const { createApp } = Vue;

createApp({
    data() {
        return {
            user: null,
            token: localStorage.getItem('token'),
            departments: [],
            doctors: [],
            appointments: [],
            loading: false,
            error: null
        }
    },
    mounted() {
        if (this.token) {
            this.getUserInfo();
        }
        this.loadDepartments();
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
                        'Authorization': `Bearer ${this.token}`
                    }
                });
                
                if (response.ok) {
                    const data = await response.json();
                    this.user = data.user;
                } else {
                    this.logout();
                }
            } catch (error) {
                console.error('Failed to get user info:', error);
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
                    this.loadAppointments();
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
            this.token = null;
            localStorage.removeItem('token');
            window.location.href = '/login';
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
}).mount('#app');
