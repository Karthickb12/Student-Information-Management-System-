# Student Management System - Login Setup Guide

## Overview
You now have a complete authentication system with three different user roles:
- **Student** - Can view their own details
- **Teacher** - Can view all student details  
- **Admin** - Can view both student and teacher details

## Setup Instructions

### Step 1: Create Migrations
Run the following command to create migrations for the new models (Student, Teacher, Admin):

```bash
python manage.py makemigrations
```

### Step 2: Apply Migrations
Apply the migrations to update your database:

```bash
python manage.py migrate
```

### Step 3: Create a Superuser (Admin)
Create an admin account that can access Django admin:

```bash
python manage.py createsuperuser
```

Follow the prompts to enter:
- Username: (e.g., `admin`)
- Email: (e.g., `admin@example.com`)
- Password: (enter a secure password)

### Step 4: Create Test Users and Profiles

You can create test users either through Django shell or through the admin panel.

#### Option A: Using Django Shell (Quick)

```bash
python manage.py shell
```

Then run these commands:

```python
from django.contrib.auth.models import User
from studentapp.models import Student, Teacher, Admin

# Create a student user and profile
student_user = User.objects.create_user(username='student1', password='password123')
Student.objects.create(
    user=student_user,
    name='John Doe',
    email='john@example.com',
    department='Computer Science',
    roll_number='CS001'
)

# Create a teacher user and profile
teacher_user = User.objects.create_user(username='teacher1', password='password123')
Teacher.objects.create(
    user=teacher_user,
    name='Dr. Smith',
    email='smith@example.com',
    subject='Data Structures',
    department='Computer Science'
)

# Create an admin user and profile
admin_user = User.objects.create_user(username='admin1', password='password123')
Admin.objects.create(
    user=admin_user,
    name='Administrator',
    email='admin@example.com'
)

exit()
```

#### Option B: Using Django Admin Panel

1. Start the development server:
   ```bash
   python manage.py runserver
   ```

2. Go to `http://127.0.0.1:8000/admin/`

3. Login with your superuser credentials

4. Create Student, Teacher, and Admin profiles through the admin interface

### Step 5: Test the Login System

1. Start the development server (if not already running):
   ```bash
   python manage.py runserver
   ```

2. Go to `http://127.0.0.1:8000/login/`

3. Test with different user roles:
   - **Student Login**: Username: `student1`, Password: `password123`
   - **Teacher Login**: Username: `teacher1`, Password: `password123`
   - **Admin Login**: Username: `admin1`, Password: `password123`

## Features

### Student Dashboard
- Login as a student
- View their own profile details (name, roll number, email, department)
- Logout functionality

### Teacher Dashboard
- Login as a teacher
- View their profile (name, subject, department, email)
- See a complete list of all students with their details
- Logout functionality

### Admin Dashboard
- Login as an admin
- View their profile
- See statistics (total students, total teachers)
- View all students in a table
- View all teachers in a table
- Logout functionality

## URL Routes

| Route | Purpose |
|-------|---------|
| `/login/` | Login page with role selection |
| `/logout/` | Logout and redirect to login |
| `/student-dashboard/` | Student dashboard (requires login as student) |
| `/teacher-dashboard/` | Teacher dashboard (requires login as teacher) |
| `/admin-dashboard/` | Admin dashboard (requires login as admin) |
| `/` | Home page (original functionality) |

## Important Notes

1. **Login Required**: All dashboard pages require authentication. If a non-authenticated user tries to access them, they'll be redirected to the login page.

2. **Role-Based Access**: Each role can only access their own dashboard. The system checks if the user has the corresponding profile (Student, Teacher, or Admin).

3. **User Profile Required**: To login as a specific role, the user must have a corresponding profile in the database (e.g., a Student record linked to the User).

4. **Database Changes**: The Student model now requires a `roll_number` field. If you have existing students, you'll need to add this field to them through the Django shell or admin panel before they can be viewed properly.

## Troubleshooting

### Migration Errors
If you get migration errors:
```bash
python manage.py makemigrations --empty studentapp --name fix_models
# Edit the generated migration file as needed
python manage.py migrate
```

### No Students Showing
Make sure students have their User accounts created and linked properly:
```bash
python manage.py shell
from studentapp.models import Student
from django.contrib.auth.models import User

# Check existing students
print(Student.objects.all())

# View a specific student
student = Student.objects.first()
print(f"Name: {student.name}, User: {student.user.username}")
```

### Login Not Working
1. Verify the user exists in the database
2. Check that the password is correct
3. Ensure the user has a corresponding profile (Student, Teacher, or Admin)
4. Check browser console for any JavaScript errors

## Additional Customization

You can customize the dashboards by editing:
- `studentapp/templates/login.html` - Login page styling
- `studentapp/templates/student_dashboard.html` - Student dashboard
- `studentapp/templates/teacher_dashboard.html` - Teacher dashboard
- `studentapp/templates/admin_dashboard.html` - Admin dashboard

## Security Notes

- In production, change `DEBUG = False` in settings.py
- Use environment variables for sensitive settings
- Implement CSRF protection (already enabled)
- Add password validators
- Consider using HTTPS
- Add rate limiting for login attempts
