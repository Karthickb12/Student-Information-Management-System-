import io
import csv
from datetime import date, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q, Avg, Sum
from django.http import FileResponse, HttpResponse, HttpResponseForbidden
from django.core.paginator import Paginator
from django.utils import timezone
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

from .models import (
    Department,
    Subject,
    Student,
    Teacher,
    Admin,
    Attendance,
    Mark,
    Assignment,
    Submission,
    LeaveRequest,
    Notice,
    Timetable,
    Notification,
    ActivityLog,
    Complaint,
)
from .decorators import admin_required, student_required, teacher_required
from .forms import (
    AttendanceForm,
    MarkForm,
    DepartmentForm,
    SubjectForm,
    StudentProfileForm,
    TeacherProfileForm,
    AdminProfileForm,
    LeaveRequestForm,
    AssignmentForm,
    SubmissionForm,
    NoticeForm,
    TimetableForm,
    ComplaintForm,
    ComplaintFeedbackForm,
    ComplaintActionForm,
    TeacherComplaintRemarkForm,
)

# Helper function for logging activity
def log_activity(user, action, details):
    ActivityLog.objects.create(user=user, action=action, details=details)

# Custom error views
def custom_403(request, exception=None):
    return render(request, '403.html', status=403)

def custom_404(request, exception=None):
    return render(request, '404.html', status=404)


def index(request):
    if request.user.is_authenticated:
        if hasattr(request.user, 'student'):
            return redirect('student_dashboard')
        if hasattr(request.user, 'teacher'):
            return redirect('teacher_dashboard')
        if hasattr(request.user, 'admin'):
            return redirect('admin_dashboard')
    return render(request, 'index.html')


def login_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user_type = request.POST.get('user_type')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            # Auto-detect role if user_type not provided
            if not user_type:
                if hasattr(user, 'admin'):
                    user_type = 'admin'
                elif hasattr(user, 'teacher'):
                    user_type = 'teacher'
                elif hasattr(user, 'student'):
                    user_type = 'student'

            if user_type == 'student' and hasattr(user, 'student'):
                login(request, user)
                log_activity(user, "login", "Logged in as Student")
                return redirect('student_dashboard')
            elif user_type == 'teacher' and hasattr(user, 'teacher'):
                login(request, user)
                log_activity(user, "login", "Logged in as Teacher")
                return redirect('teacher_dashboard')
            elif user_type == 'admin' and hasattr(user, 'admin'):
                login(request, user)
                log_activity(user, "login", "Logged in as Admin")
                return redirect('admin_dashboard')

            error = 'Selected role does not match your account profile.'
        else:
            error = 'Invalid username or password.'

    return render(request, 'login.html', {'error': error})


@login_required(login_url='login')
def logout_view(request):
    log_activity(request.user, "logout", "Logged out from session")
    logout(request)
    return redirect('login')


# Profile views
@login_required(login_url='login')
def profile_view(request):
    user = request.user
    student = getattr(user, 'student', None)
    teacher = getattr(user, 'teacher', None)
    admin_profile = getattr(user, 'admin', None)

    if request.method == 'POST':
        if student:
            form = StudentProfileForm(request.POST, request.FILES, instance=student)
            if form.is_valid():
                form.save()
                log_activity(user, "profile_edit", "Updated student profile details")
                messages.success(request, "Profile updated successfully.")
                return redirect('profile')
        elif teacher:
            form = TeacherProfileForm(request.POST, request.FILES, instance=teacher)
            if form.is_valid():
                form.save()
                log_activity(user, "profile_edit", "Updated teacher profile details")
                messages.success(request, "Profile updated successfully.")
                return redirect('profile')
        elif admin_profile:
            form = AdminProfileForm(request.POST, request.FILES, instance=admin_profile)
            if form.is_valid():
                form.save()
                log_activity(user, "profile_edit", "Updated admin profile details")
                messages.success(request, "Profile updated successfully.")
                return redirect('profile')
    else:
        if student:
            form = StudentProfileForm(instance=student)
        elif teacher:
            form = TeacherProfileForm(instance=teacher)
        elif admin_profile:
            form = AdminProfileForm(instance=admin_profile)
        else:
            form = None

    return render(request, 'profile.html', {
        'form': form,
        'student': student,
        'teacher': teacher,
        'admin': admin_profile
    })


@login_required(login_url='login')
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            log_activity(request.user, "change_password", "Password updated successfully")
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'change_password.html', {'form': form})


# Notifications view
@login_required(login_url='login')
def notifications_view(request):
    notifs = request.user.notifications.all()
    return render(request, 'notifications.html', {'notifications': notifs})


@login_required(login_url='login')
def mark_notification_read(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, user=request.user)
    notif.is_read = True
    notif.save()
    return redirect('notifications')


# Student views
@student_required
def student_dashboard(request):
    student = request.user.student
    
    # Calculate attendance %
    attendances = student.attendances.all()
    total_att = attendances.count()
    present_att = attendances.filter(status=Attendance.STATUS_PRESENT).count()
    attendance_pct = round((present_att / total_att * 100), 2) if total_att else 100.0

    # Calculate overall Grade & Average marks
    marks = student.marks.all()
    total_obtained = sum(m.obtained_marks for m in marks)
    total_max = sum(m.total_marks for m in marks)
    overall_avg = round((total_obtained / total_max * 100), 2) if total_max else 0.0

    # Assignments
    assignments = Assignment.objects.filter(subject__department=student.department)
    submitted_assignments = Submission.objects.filter(student=student).values_list('assignment_id', flat=True)
    pending_assignments_count = assignments.exclude(id__in=submitted_assignments).count()

    recent_notifications = request.user.notifications.filter(is_read=False)[:5]

    return render(request, 'student_dashboard.html', {
        'student': student,
        'attendance_percentage': attendance_pct,
        'average_marks': overall_avg,
        'pending_assignments': pending_assignments_count,
        'recent_notifications': recent_notifications,
        'marks_count': marks.count()
    })


@student_required
def student_attendance(request):
    student = request.user.student
    attendance_records = student.attendances.select_related('subject').order_by('-date')
    attendance_summary = student.attendances.values('subject__title').annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status=Attendance.STATUS_PRESENT)),
        absent=Count('id', filter=Q(status=Attendance.STATUS_ABSENT)),
        leave=Count('id', filter=Q(status=Attendance.STATUS_LEAVE)),
    )
    # Calculate percentage for each subject
    for item in attendance_summary:
        total = item['total']
        present = item['present']
        item['percentage'] = round((present / total * 100), 2) if total else 0.0

    return render(request, 'student_attendance.html', {
        'student': student,
        'attendance_records': attendance_records,
        'attendance_summary': attendance_summary,
    })


@student_required
def student_marks(request):
    student = request.user.student
    marks = student.marks.select_related('subject').order_by('-exam_date')
    
    total_obtained = sum(m.obtained_marks for m in marks)
    total_max = sum(m.total_marks for m in marks)
    overall_avg = round((total_obtained / total_max * 100), 2) if total_max else 0.0
    
    if overall_avg >= 90:
        overall_grade = 'A+'
    elif overall_avg >= 80:
        overall_grade = 'A'
    elif overall_avg >= 70:
        overall_grade = 'B+'
    elif overall_avg >= 60:
        overall_grade = 'B'
    elif overall_avg >= 50:
        overall_grade = 'C'
    else:
        overall_grade = 'F'

    return render(request, 'student_marks.html', {
        'student': student,
        'marks': marks,
        'total_obtained': total_obtained,
        'total_max': total_max,
        'overall_average': overall_avg,
        'overall_grade': overall_grade
    })


# Teacher views
@teacher_required
def teacher_dashboard(request):
    teacher = request.user.teacher
    students_count = Student.objects.filter(department=teacher.department).count() if teacher.department else Student.objects.count()
    assigned_subjects_count = teacher.assigned_subjects.count()
    
    # Statistics
    assignments = Assignment.objects.filter(teacher=teacher)
    submissions_count = Submission.objects.filter(assignment__teacher=teacher).count()
    pending_leaves = LeaveRequest.objects.filter(student__department=teacher.department, status=LeaveRequest.STATUS_PENDING).count()

    return render(request, 'teacher_dashboard.html', {
        'teacher': teacher,
        'students_count': students_count,
        'assigned_subjects_count': assigned_subjects_count,
        'assignments_count': assignments.count(),
        'submissions_count': submissions_count,
        'pending_leaves_count': pending_leaves
    })


@teacher_required
def teacher_students(request):
    teacher = request.user.teacher
    
    query = request.GET.get('q', '')
    roll_query = request.GET.get('roll', '')
    semester_query = request.GET.get('semester', '')
    sort_by = request.GET.get('sort', 'name')

    students = Student.objects.filter(department=teacher.department) if teacher.department else Student.objects.all()

    if query:
        students = students.filter(name__icontains=query)
    if roll_query:
        students = students.filter(roll_number__icontains=roll_query)
    if semester_query:
        students = students.filter(semester=semester_query)

    students = students.order_by(sort_by)

    paginator = Paginator(students, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'teacher_students.html', {
        'page_obj': page_obj,
        'query': query,
        'roll_query': roll_query,
        'semester_query': semester_query,
        'sort_by': sort_by,
        'semesters': range(1, 9)
    })


@teacher_required
def teacher_attendance(request):
    teacher = request.user.teacher
    subjects = teacher.assigned_subjects.all()
    selected_subject = None
    subject_id = request.GET.get('subject') or request.POST.get('subject')
    attendance_date = request.GET.get('date', date.today().isoformat())

    if subject_id:
        selected_subject = subjects.filter(id=subject_id).first()

    students = Student.objects.filter(department=teacher.department) if teacher.department else Student.objects.all()
    
    if request.method == 'POST' and selected_subject:
        for student in students:
            status = request.POST.get(f'status_{student.id}', Attendance.STATUS_ABSENT)
            remarks = request.POST.get(f'remarks_{student.id}', '').strip()
            
            Attendance.objects.update_or_create(
                student=student,
                subject=selected_subject,
                date=attendance_date,
                defaults={'status': status, 'remarks': remarks},
            )
            
            # Trigger low attendance warning helper
            att_records = student.attendances.all()
            total_att = att_records.count()
            present_att = att_records.filter(status=Attendance.STATUS_PRESENT).count()
            att_pct = (present_att / total_att * 100) if total_att else 100.0
            
            if att_pct < 75.0 and total_att >= 4:
                Notification.objects.update_or_create(
                    user=student.user,
                    notification_type='low_attendance',
                    message=f"Warning: Your attendance in general / {selected_subject.title} has fallen to {round(att_pct, 2)}%."
                )

        log_activity(request.user, "attendance_update", f"Marked attendance for {selected_subject} on {attendance_date}")
        messages.success(request, 'Attendance records saved successfully.')
        return redirect(f'/teacher-attendance/?subject={selected_subject.id}&date={attendance_date}')

    attendance_qs = Attendance.objects.filter(subject=selected_subject, date=attendance_date) if selected_subject else Attendance.objects.none()
    attendance_status = {record.student_id: record.status for record in attendance_qs}
    attendance_remarks = {record.student_id: record.remarks for record in attendance_qs}

    students_list = []
    for s in students:
        s.current_status = attendance_status.get(s.id, 'present')
        s.current_remarks = attendance_remarks.get(s.id, '')
        students_list.append(s)

    return render(request, 'teacher_attendance.html', {
        'teacher': teacher,
        'subjects': subjects,
        'selected_subject': selected_subject,
        'attendance_date': attendance_date,
        'students': students_list,
        'status_choices': Attendance.STATUS_CHOICES,
    })


@teacher_required
def teacher_marks(request):
    teacher = request.user.teacher
    subjects = teacher.assigned_subjects.all()
    selected_subject = None
    subject_id = request.GET.get('subject') or request.POST.get('subject')

    if subject_id:
        selected_subject = subjects.filter(id=subject_id).first()

    students = Student.objects.filter(department=teacher.department) if teacher.department else Student.objects.all()
    
    if request.method == 'POST' and selected_subject:
        exam_date = request.POST.get('exam_date', date.today().isoformat())
        total_marks = int(request.POST.get('total_marks', 100))
        
        for student in students:
            obtained = request.POST.get(f'marks_{student.id}')
            if obtained is not None and obtained != '':
                obtained_marks = int(obtained)
                # Cap obtained marks at total marks
                if obtained_marks > total_marks:
                    obtained_marks = total_marks

                # Find existing or create new Mark record
                mark_rec, created = Mark.objects.get_or_create(
                    student=student,
                    subject=selected_subject,
                    exam_date=exam_date,
                    defaults={'obtained_marks': obtained_marks, 'total_marks': total_marks}
                )
                if not created:
                    mark_rec.obtained_marks = obtained_marks
                    mark_rec.total_marks = total_marks
                    mark_rec.save()

        log_activity(request.user, "marks_update", f"Added/Updated marks for subject {selected_subject}")
        messages.success(request, 'Subject marks submitted successfully.')
        return redirect(f'/teacher-marks/?subject={selected_subject.id}')

    recent_marks = Mark.objects.filter(subject=selected_subject).select_related('student') if selected_subject else Mark.objects.none()
    student_marks_dict = {m.student_id: m.obtained_marks for m in recent_marks}
    total_marks_val = recent_marks.first().total_marks if recent_marks.exists() else 100
    exam_date_val = recent_marks.first().exam_date.isoformat() if recent_marks.exists() else date.today().isoformat()

    students_list = []
    for s in students:
        s.current_marks = student_marks_dict.get(s.id, '')
        students_list.append(s)

    return render(request, 'teacher_marks.html', {
        'teacher': teacher,
        'subjects': subjects,
        'selected_subject': selected_subject,
        'students': students_list,
        'total_marks_val': total_marks_val,
        'exam_date_val': exam_date_val
    })


# Admin views
@admin_required
def admin_dashboard(request):
    admin_user = request.user.admin
    students_count = Student.objects.count()
    teachers_count = Teacher.objects.count()
    department_count = Department.objects.count()
    subject_count = Subject.objects.count()

    # Overall Attendance Percentage
    total_att = Attendance.objects.count()
    present_att = Attendance.objects.filter(status=Attendance.STATUS_PRESENT).count()
    overall_att_pct = round((present_att / total_att * 100), 2) if total_att else 100.0

    recent_activities = ActivityLog.objects.select_related('user').all()[:10]

    # Chart.js parameters
    dept_names = list(Department.objects.values_list('code', flat=True))
    dept_student_counts = []
    for code in dept_names:
        dept_student_counts.append(Student.objects.filter(department__code=code).count())

    return render(request, 'admin_dashboard.html', {
        'admin': admin_user,
        'student_count': students_count,
        'teacher_count': teachers_count,
        'department_count': department_count,
        'subject_count': subject_count,
        'attendance_percentage': overall_att_pct,
        'recent_activities': recent_activities,
        'dept_names': dept_names,
        'dept_student_counts': dept_student_counts,
        'leaves_pending': LeaveRequest.objects.filter(status=LeaveRequest.STATUS_PENDING).count(),
        'assignments_count': Assignment.objects.count()
    })


@admin_required
def admin_departments(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            log_activity(request.user, "create_department", f"Created department {form.cleaned_data['name']}")
            messages.success(request, "Department created successfully.")
            return redirect('admin_departments')
    else:
        form = DepartmentForm()
    depts = Department.objects.annotate(
        student_count=Count('students', distinct=True),
        teacher_count=Count('teachers', distinct=True)
    )
    return render(request, 'admin_departments.html', {'form': form, 'departments': depts})


@admin_required
def admin_subjects(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            subject = form.save()
            log_activity(request.user, "create_subject", f"Created subject {subject.title}")
            messages.success(request, "Subject created successfully.")
            return redirect('admin_subjects')
    else:
        form = SubjectForm()
    subjects = Subject.objects.select_related('department').all()
    
    # Assign teacher functionality
    teachers = Teacher.objects.all()
    if request.GET.get('assign_teacher'):
        teacher_id = request.GET.get('teacher_id')
        sub_id = request.GET.get('sub_id')
        if teacher_id and sub_id:
            teacher_obj = get_object_or_404(Teacher, id=teacher_id)
            sub_obj = get_object_or_404(Subject, id=sub_id)
            teacher_obj.assigned_subjects.add(sub_obj)
            log_activity(request.user, "assign_subject", f"Assigned teacher {teacher_obj.name} to subject {sub_obj.title}")
            messages.success(request, f"Assigned {teacher_obj.name} to {sub_obj.title}")
            return redirect('admin_subjects')

    return render(request, 'admin_subjects.html', {'form': form, 'subjects': subjects, 'teachers': teachers})


# Timetable views
@login_required(login_url='login')
def view_timetable(request):
    user = request.user
    student = getattr(user, 'student', None)
    teacher = getattr(user, 'teacher', None)
    
    slots = Timetable.objects.select_related('department', 'subject', 'teacher')
    
    if student:
        slots = slots.filter(department=student.department, semester=student.semester)
    elif teacher:
        slots = slots.filter(teacher=teacher)
    else: # Admin
        dept_id = request.GET.get('department')
        sem = request.GET.get('semester')
        if dept_id:
            slots = slots.filter(department_id=dept_id)
        if sem:
            slots = slots.filter(semester=sem)
            
    days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday']
    timetable_grid = {day: [] for day in days}
    for slot in slots:
        timetable_grid[slot.day_of_week].append(slot)
        
    for day in days:
        timetable_grid[day].sort(key=lambda s: s.start_time)

    departments = Department.objects.all()
    return render(request, 'timetable_view.html', {
        'timetable_grid': timetable_grid,
        'departments': departments,
        'days': [d.title() for d in days]
    })


@admin_required
def admin_timetable(request):
    if request.method == 'POST':
        form = TimetableForm(request.POST)
        if form.is_valid():
            form.save()
            log_activity(request.user, "create_timetable", "Created new timetable slot")
            messages.success(request, "Timetable slot added successfully.")
            return redirect('admin_timetable')
    else:
        form = TimetableForm()
        
    slots = Timetable.objects.select_related('department', 'subject', 'teacher').all()
    return render(request, 'admin_timetable.html', {'form': form, 'slots': slots})


@admin_required
def delete_timetable_slot(request, slot_id):
    slot = get_object_or_404(Timetable, id=slot_id)
    slot.delete()
    log_activity(request.user, "delete_timetable", "Deleted timetable slot")
    messages.success(request, "Timetable slot deleted.")
    return redirect('admin_timetable')


# Leave Management
@login_required(login_url='login')
def student_leaves(request):
    if not hasattr(request.user, 'student'):
        return redirect('login')
        
    student = request.user.student
    if request.method == 'POST':
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.student = student
            leave.save()
            log_activity(request.user, "leave_request", f"Submitted leave request from {leave.start_date} to {leave.end_date}")
            messages.success(request, "Leave request submitted successfully.")
            return redirect('student_leaves')
    else:
        form = LeaveRequestForm()
        
    leaves = student.leave_requests.all().order_by('-created_at')
    return render(request, 'student_leaves.html', {'form': form, 'leaves': leaves})


@login_required(login_url='login')
def delete_leave(request, leave_id):
    if not hasattr(request.user, 'student'):
        return redirect('login')
        
    student = request.user.student
    leave = get_object_or_404(LeaveRequest, id=leave_id, student=student)
    
    # Check if the leave request is still pending
    if leave.status != LeaveRequest.STATUS_PENDING:
        messages.error(request, "Only pending leave requests can be deleted.")
        return redirect('student_leaves')
        
    leave.delete()
    log_activity(request.user, "leave_delete", f"Deleted leave request: {leave.start_date} to {leave.end_date}")
    messages.success(request, "Leave request deleted successfully.")
    return redirect('student_leaves')


@login_required(login_url='login')
def manage_leaves(request):
    user = request.user
    if hasattr(user, 'teacher'):
        dept = user.teacher.department
        leaves = LeaveRequest.objects.filter(student__department=dept).select_related('student').order_by('-created_at')
    elif hasattr(user, 'admin'):
        leaves = LeaveRequest.objects.select_related('student').order_by('-created_at')
    else:
        return redirect('login')
        
    return render(request, 'manage_leaves.html', {'leaves': leaves})


@login_required(login_url='login')
def review_leave(request, leave_id, action):
    leave = get_object_or_404(LeaveRequest, id=leave_id)
    user = request.user
    
    if not hasattr(user, 'teacher') and not hasattr(user, 'admin'):
        return redirect('login')
        
    if action == 'approve':
        leave.status = LeaveRequest.STATUS_APPROVED
    elif action == 'reject':
        leave.status = LeaveRequest.STATUS_REJECTED
        
    if hasattr(user, 'teacher'):
        leave.reviewed_by = user.teacher
    leave.reviewed_at = timezone.now()
    leave.save()
    
    # Send Notification
    Notification.objects.create(
        user=leave.student.user,
        notification_type='leave_status',
        message=f"Your leave request from {leave.start_date} has been {leave.status}."
    )
    
    log_activity(user, "leave_review", f"Reviewed leave request: {action.upper()}")
    messages.success(request, f"Leave request {leave.status} successfully.")
    return redirect('manage_leaves')


# Assignment module
@student_required
def student_assignments(request):
    student = request.user.student
    assignments = Assignment.objects.filter(subject__department=student.department).select_related('subject', 'teacher').order_by('-due_date')
    
    # Add submission details to each assignment
    for assign in assignments:
        assign.submission = Submission.objects.filter(assignment=assign, student=student).first()
        
    return render(request, 'student_assignments.html', {'assignments': assignments})


@student_required
def submit_assignment(request, assign_id):
    assignment = get_object_or_404(Assignment, id=assign_id)
    student = request.user.student
    
    # Prevent double submission
    existing = Submission.objects.filter(assignment=assignment, student=student).first()
    
    if request.method == 'POST':
        form = SubmissionForm(request.POST, request.FILES, instance=existing)
        if form.is_valid():
            sub = form.save(commit=False)
            sub.assignment = assignment
            sub.student = student
            sub.save()
            log_activity(request.user, "assignment_submit", f"Submitted assignment file for: {assignment.title}")
            messages.success(request, "Assignment file submitted successfully.")
            return redirect('student_assignments')
    else:
        form = SubmissionForm(instance=existing)
        
    return render(request, 'submit_assignment.html', {'form': form, 'assignment': assignment, 'existing': existing})


@login_required(login_url='login')
def manage_assignments(request):
    user = request.user
    if not hasattr(user, 'teacher') and not hasattr(user, 'admin'):
        return redirect('login')
        
    if hasattr(user, 'teacher'):
        teacher = user.teacher
        assignments = Assignment.objects.filter(teacher=teacher).select_related('subject')
        if request.method == 'POST':
            form = AssignmentForm(request.POST, request.FILES, teacher=teacher)
            if form.is_valid():
                assign = form.save(commit=False)
                assign.teacher = teacher
                assign.save()
                
                # Notify enrolled students
                students = Student.objects.filter(department=teacher.department)
                for stud in students:
                    Notification.objects.create(
                        user=stud.user,
                        notification_type='assignment_due',
                        message=f"New assignment uploaded: {assign.title}. Due {assign.due_date}."
                    )
                    
                log_activity(user, "upload_assignment", f"Uploaded assignment {assign.title}")
                messages.success(request, "Assignment uploaded and students notified.")
                return redirect('manage_assignments')
        else:
            form = AssignmentForm(teacher=teacher)
    else: # Admin
        assignments = Assignment.objects.select_related('subject', 'teacher').all()
        form = None # Admin views list only or manages in Django Admin
        
    return render(request, 'manage_assignments.html', {'assignments': assignments, 'form': form})


@teacher_required
def view_submissions(request, assign_id):
    assignment = get_object_or_404(Assignment, id=assign_id, teacher=request.user.teacher)
    submissions = assignment.submissions.select_related('student').all()
    return render(request, 'view_submissions.html', {'submissions': submissions, 'assignment': assignment})


@teacher_required
def grade_submission(request, sub_id):
    submission = get_object_or_404(Submission, id=sub_id, assignment__teacher=request.user.teacher)
    if request.method == 'POST':
        grade = request.POST.get('grade')
        feedback = request.POST.get('feedback')
        submission.grade = grade
        submission.feedback = feedback
        submission.save()
        
        # Notify student
        Notification.objects.create(
            user=submission.student.user,
            notification_type='leave_status', # General category or notice
            message=f"Your assignment submission for {submission.assignment.title} has been graded: {grade}."
        )
        
        log_activity(request.user, "grade_assignment", f"Graded submission for student {submission.student}")
        messages.success(request, "Grade and feedback recorded.")
        return redirect('view_submissions', assign_id=submission.assignment.id)
        
    return render(request, 'grade_submission.html', {'submission': submission})


# Notices
@login_required(login_url='login')
def view_notices(request):
    user = request.user
    if hasattr(user, 'student'):
        notices = Notice.objects.filter(Q(notice_type=Notice.TYPE_ANNOUNCEMENT) | Q(department=user.student.department))
    elif hasattr(user, 'teacher'):
        notices = Notice.objects.filter(Q(notice_type=Notice.TYPE_ANNOUNCEMENT) | Q(department=user.teacher.department))
    else:
        notices = Notice.objects.all()
        
    return render(request, 'view_notices.html', {'notices': notices.order_by('-created_at')})


@login_required(login_url='login')
def create_notice(request):
    user = request.user
    if not hasattr(user, 'teacher') and not hasattr(user, 'admin'):
        return redirect('login')
        
    if request.method == 'POST':
        form = NoticeForm(request.POST, user=user)
        if form.is_valid():
            notice = form.save(commit=False)
            notice.author = user
            if hasattr(user, 'teacher'):
                notice.notice_type = Notice.TYPE_DEPARTMENT
                notice.department = user.teacher.department
            notice.save()
            
            # Send Notification
            students = Student.objects.all()
            if notice.notice_type == Notice.TYPE_DEPARTMENT and notice.department:
                students = students.filter(department=notice.department)
            for stud in students:
                Notification.objects.create(
                    user=stud.user,
                    notification_type='new_notice',
                    message=f"New Notice posted: {notice.title}"
                )
                
            log_activity(user, "create_notice", f"Created notice: {notice.title}")
            messages.success(request, "Notice posted successfully.")
            return redirect('view_notices')
    else:
        form = NoticeForm(user=user)
        
    return render(request, 'create_notice.html', {'form': form})


# Admin Reports
@admin_required
def admin_reports(request):
    students = Student.objects.all().order_by('name')
    return render(request, 'admin_reports.html', {'students': students})


@admin_required
def admin_marks(request):
    marks = Mark.objects.select_related('student', 'subject').all().order_by('-exam_date')
    
    # Filter functionality
    dept_id = request.GET.get('department')
    sem = request.GET.get('semester')
    if dept_id:
        marks = marks.filter(student__department_id=dept_id)
    if sem:
        marks = marks.filter(student__semester=sem)
        
    departments = Department.objects.all()
    return render(request, 'admin_marks.html', {'marks': marks, 'departments': departments})


@admin_required
def admin_attendance_report(request):
    attendance_data = Student.objects.annotate(
        total_attendance=Count('attendances'),
        present_count=Count('attendances', filter=Q(attendances__status=Attendance.STATUS_PRESENT)),
    ).order_by('-total_attendance')
    
    for item in attendance_data:
        total = item.total_attendance
        present = item.present_count
        item.attendance_percentage = round((present / total * 100), 2) if total else 100.0

    return render(request, 'attendance_report.html', {
        'attendance_data': attendance_data,
    })


# Profile Edit and Home
@login_required(login_url='login')
def edit_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if not hasattr(request.user, 'teacher') and not hasattr(request.user, 'admin'):
        return redirect('login')

    if request.method == 'POST':
        student.name = request.POST.get('name', student.name)
        student.email = request.POST.get('email', student.email)
        student.phone = request.POST.get('phone', student.phone)
        student.address = request.POST.get('address', student.address)
        student.roll_number = request.POST.get('roll_number', student.roll_number)
        
        dept_id = request.POST.get('department')
        if dept_id:
            student.department = Department.objects.filter(id=dept_id).first()
            
        sem = request.POST.get('semester')
        if sem:
            student.semester = int(sem)
            
        student.save()
        log_activity(request.user, "edit_student", f"Updated student profile: {student.name}")
        messages.success(request, 'Student details updated.')
        return redirect('teacher_students' if hasattr(request.user, 'teacher') else 'admin_dashboard')

    departments = Department.objects.all()
    return render(request, 'edit_student.html', {'student': student, 'departments': departments})


@login_required(login_url='login')
def edit_teacher(request, teacher_id):
    teacher_obj = get_object_or_404(Teacher, id=teacher_id)
    if not hasattr(request.user, 'admin'):
        return redirect('login')

    if request.method == 'POST':
        teacher_obj.name = request.POST.get('name', teacher_obj.name)
        teacher_obj.email = request.POST.get('email', teacher_obj.email)
        teacher_obj.subject = request.POST.get('subject', teacher_obj.subject)
        
        dept_id = request.POST.get('department')
        if dept_id:
            teacher_obj.department = Department.objects.filter(id=dept_id).first()
            
        teacher_obj.phone = request.POST.get('phone', teacher_obj.phone)
        teacher_obj.address = request.POST.get('address', teacher_obj.address)
        teacher_obj.save()
        
        log_activity(request.user, "edit_teacher", f"Updated teacher profile: {teacher_obj.name}")
        messages.success(request, 'Teacher details updated.')
        return redirect('admin_dashboard')

    departments = Department.objects.all()
    return render(request, 'edit_teacher.html', {'teacher': teacher_obj, 'departments': departments})


def home(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        dept_id = request.POST.get('department')
        roll_number = request.POST.get('roll_number')
        
        department = Department.objects.filter(id=dept_id).first() if dept_id else None
        
        Student.objects.create(
            name=name,
            email=email,
            department=department,
            roll_number=roll_number,
        )
        return redirect('home')

    students = Student.objects.all()
    departments = Department.objects.all()
    return render(request, 'home.html', {'students': students, 'departments': departments})


@login_required(login_url='login')
def delete_student(request, student_id=None):
    if student_id:
        student = get_object_or_404(Student, id=student_id)
        if not hasattr(request.user, 'admin'):
            return redirect('login')
        if request.method == 'POST':
            student.delete()
            log_activity(request.user, "delete_student", f"Deleted student: {student.name}")
            messages.success(request, "Student profile deleted successfully.")
            return redirect('admin_dashboard')
        return render(request, 'confirm_delete.html', {'student': student, 'type': 'student'})

    if request.method == 'POST':
        sid = request.POST.get('student_id')
        student = get_object_or_404(Student, id=sid)
        student.delete()
        log_activity(request.user, "delete_student", f"Deleted student: {student.name}")
    return redirect('home')


# PDF Generation view
@admin_required
def export_student_pdf(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#0b2545'),
        alignment=1, # Center
        spaceAfter=20
    )
    subtitle_style = ParagraphStyle(
        'SubtitleStyle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#61708a'),
        alignment=1,
        spaceAfter=20
    )
    header_style = ParagraphStyle(
        'HeaderStyle',
        parent=styles['Heading3'],
        fontSize=14,
        textColor=colors.HexColor('#0b2545'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    story.append(Paragraph("ACADEMIC REPORT CARD", title_style))
    story.append(Paragraph(f"Generated on {timezone.now().date()}", subtitle_style))
    
    # Info Table
    info_data = [
        [Paragraph("<b>Student Name:</b>", styles['Normal']), Paragraph(student.name, styles['Normal']),
         Paragraph("<b>Roll Number:</b>", styles['Normal']), Paragraph(student.roll_number, styles['Normal'])],
        [Paragraph("<b>Department:</b>", styles['Normal']), Paragraph(str(student.department), styles['Normal']),
         Paragraph("<b>Semester:</b>", styles['Normal']), Paragraph(f"Semester {student.semester}", styles['Normal'])],
        [Paragraph("<b>Email:</b>", styles['Normal']), Paragraph(student.email, styles['Normal']),
         Paragraph("<b>Phone:</b>", styles['Normal']), Paragraph(student.phone or "N/A", styles['Normal'])]
    ]
    info_table = Table(info_data, colWidths=[110, 160, 110, 160])
    info_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))
    
    story.append(Paragraph("Subject-Wise Marks Performance", header_style))
    
    marks = student.marks.select_related('subject')
    marks_data = [["Subject Code", "Subject Title", "Exam Date", "Obtained Marks", "Total Marks", "Grade", "Percentage"]]
    
    total_obtained = 0
    total_max = 0
    
    for m in marks:
        marks_data.append([
            m.subject.code,
            m.subject.title,
            str(m.exam_date),
            str(m.obtained_marks),
            str(m.total_marks),
            m.grade,
            f"{m.percentage}%"
        ])
        total_obtained += m.obtained_marks
        total_max += m.total_marks
        
    marks_table = Table(marks_data, colWidths=[85, 150, 75, 75, 75, 45, 60])
    marks_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0b2545')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(marks_table)
    story.append(Spacer(1, 15))
    
    overall_percentage = round((total_obtained / total_max * 100), 2) if total_max else 0
    if overall_percentage >= 90:
        overall_grade = 'A+'
    elif overall_percentage >= 80:
        overall_grade = 'A'
    elif overall_percentage >= 70:
        overall_grade = 'B+'
    elif overall_percentage >= 60:
        overall_grade = 'B'
    elif overall_percentage >= 50:
        overall_grade = 'C'
    else:
        overall_grade = 'F'
        
    summary_data = [
        [Paragraph(f"<b>Total Obtained Marks:</b> {total_obtained} / {total_max}", styles['Normal']),
         Paragraph(f"<b>Overall Percentage:</b> {overall_percentage}%", styles['Normal']),
         Paragraph(f"<b>Overall Grade:</b> {overall_grade}", styles['Normal'])]
    ]
    summary_table = Table(summary_data, colWidths=[200, 200, 140])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    story.append(summary_table)
    
    doc.build(story)
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"Report_Card_{student.roll_number}.pdf")


# CSV Report Export
@admin_required
def export_report_csv(request, report_type):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.csv"'
    writer = csv.writer(response)

    if report_type == 'attendance':
        writer.writerow(["Roll Number", "Student Name", "Subject", "Date", "Status", "Remarks"])
        records = Attendance.objects.select_related('student', 'subject').all()
        for rec in records:
            writer.writerow([rec.student.roll_number, rec.student.name, rec.subject.title, rec.date, rec.get_status_display(), rec.remarks])
            
    elif report_type == 'marks':
        writer.writerow(["Roll Number", "Student Name", "Subject", "Exam Date", "Obtained Marks", "Total Marks", "Percentage", "Grade"])
        records = Mark.objects.select_related('student', 'subject').all()
        for rec in records:
            writer.writerow([rec.student.roll_number, rec.student.name, rec.subject.title, rec.exam_date, rec.obtained_marks, rec.total_marks, f"{rec.percentage}%", rec.grade])
            
    elif report_type == 'teachers':
        writer.writerow(["Teacher Name", "Email", "Department", "Subject", "Phone", "Address"])
        records = Teacher.objects.select_related('department').all()
        for rec in records:
            writer.writerow([rec.name, rec.email, rec.department, rec.subject, rec.phone, rec.address])
            
    elif report_type == 'departments':
        writer.writerow(["Department Code", "Department Name", "Students Count", "Teachers Count"])
        records = Department.objects.annotate(
            student_count=Count('students', distinct=True),
            teacher_count=Count('teachers', distinct=True)
        ).all()
        for rec in records:
            writer.writerow([rec.code, rec.name, rec.student_count, rec.teacher_count])
            
    return response


# Excel Report Export
@admin_required
def export_report_excel(request, report_type):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = report_type.title()
    
    header_font = Font(name='Arial', size=11, bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='0b2545', end_color='0b2545', fill_type='solid')
    align_center = Alignment(horizontal='center', vertical='center')
    
    if report_type == 'attendance':
        headers = ["Roll Number", "Student Name", "Subject", "Date", "Status", "Remarks"]
        for col_num, header_title in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = header_title
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            
        records = Attendance.objects.select_related('student', 'subject').all()
        for row_num, rec in enumerate(records, 2):
            ws.cell(row=row_num, column=1, value=rec.student.roll_number)
            ws.cell(row=row_num, column=2, value=rec.student.name)
            ws.cell(row=row_num, column=3, value=rec.subject.title)
            ws.cell(row=row_num, column=4, value=str(rec.date))
            ws.cell(row=row_num, column=5, value=rec.get_status_display())
            ws.cell(row=row_num, column=6, value=rec.remarks)
            
    elif report_type == 'marks':
        headers = ["Roll Number", "Student Name", "Subject", "Exam Date", "Obtained Marks", "Total Marks", "Percentage", "Grade"]
        for col_num, header_title in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = header_title
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            
        records = Mark.objects.select_related('student', 'subject').all()
        for row_num, rec in enumerate(records, 2):
            ws.cell(row=row_num, column=1, value=rec.student.roll_number)
            ws.cell(row=row_num, column=2, value=rec.student.name)
            ws.cell(row=row_num, column=3, value=rec.subject.title)
            ws.cell(row=row_num, column=4, value=str(rec.exam_date))
            ws.cell(row=row_num, column=5, value=rec.obtained_marks)
            ws.cell(row=row_num, column=6, value=rec.total_marks)
            ws.cell(row=row_num, column=7, value=f"{rec.percentage}%")
            ws.cell(row=row_num, column=8, value=rec.grade)
            
    elif report_type == 'teachers':
        headers = ["Teacher Name", "Email", "Department", "Subject/Specialty", "Phone", "Address"]
        for col_num, header_title in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = header_title
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            
        records = Teacher.objects.select_related('department').all()
        for row_num, rec in enumerate(records, 2):
            ws.cell(row=row_num, column=1, value=rec.name)
            ws.cell(row=row_num, column=2, value=rec.email)
            ws.cell(row=row_num, column=3, value=str(rec.department))
            ws.cell(row=row_num, column=4, value=rec.subject)
            ws.cell(row=row_num, column=5, value=rec.phone)
            ws.cell(row=row_num, column=6, value=rec.address)
            
    elif report_type == 'departments':
        headers = ["Department Code", "Department Name", "Total Students", "Total Teachers"]
        for col_num, header_title in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = header_title
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_center
            
        records = Department.objects.annotate(
            student_count=Count('students', distinct=True),
            teacher_count=Count('teachers', distinct=True)
        ).all()
        for row_num, rec in enumerate(records, 2):
            ws.cell(row=row_num, column=1, value=rec.code)
            ws.cell(row=row_num, column=2, value=rec.name)
            ws.cell(row=row_num, column=3, value=rec.student_count)
            ws.cell(row=row_num, column=4, value=rec.teacher_count)
            
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.xlsx"'
    return response


# ==========================================
# ONLINE COMPLAINT MANAGEMENT SYSTEM VIEWS
# ==========================================

from django.utils.timezone import now

@login_required(login_url='login')
def complaint_list(request):
    user = request.user
    
    sort_by = request.GET.get('sort', '-created_at')
    q = request.GET.get('q', '').strip()
    
    category = request.GET.get('category', '')
    priority = request.GET.get('priority', '')
    status = request.GET.get('status', '')
    department_id = request.GET.get('department', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    if hasattr(user, 'student'):
        complaints = Complaint.objects.filter(student=user.student)
    elif hasattr(user, 'teacher'):
        complaints = Complaint.objects.filter(
            Q(student__department=user.teacher.department) | Q(assigned_to=user)
        )
    elif hasattr(user, 'admin'):
        complaints = Complaint.objects.all()
    else:
        return redirect('login')

    if q:
        complaints = complaints.filter(
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(id__icontains=q) |
            Q(student__name__icontains=q) |
            Q(category__icontains=q)
        )

    if category:
        complaints = complaints.filter(category=category)
    if priority:
        complaints = complaints.filter(priority=priority)
    if status:
        complaints = complaints.filter(status=status)
    if department_id:
        complaints = complaints.filter(student__department_id=department_id)
    if date_from:
        complaints = complaints.filter(created_at__date__gte=date_from)
    if date_to:
        complaints = complaints.filter(created_at__date__lte=date_to)

    complaints = complaints.order_by(sort_by)

    paginator = Paginator(complaints, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    departments = Department.objects.all()
    
    return render(request, 'complaint_list.html', {
        'page_obj': page_obj,
        'q': q,
        'selected_category': category,
        'selected_priority': priority,
        'selected_status': status,
        'selected_department': department_id,
        'date_from': date_from,
        'date_to': date_to,
        'sort_by': sort_by,
        'departments': departments,
        'category_choices': Complaint.CATEGORY_CHOICES,
        'priority_choices': Complaint.PRIORITY_CHOICES,
        'status_choices': Complaint.STATUS_CHOICES,
    })


@student_required
def raise_complaint(request):
    if request.method == 'POST':
        form = ComplaintForm(request.POST, request.FILES)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.student = request.user.student
            complaint.status = 'pending'
            complaint.save()

            # Activity Log
            log_activity(request.user, "complaint_create", f"Submitted complaint #{complaint.id}: '{complaint.title}'")

            # Notification to student
            Notification.objects.create(
                user=request.user,
                notification_type='leave_status',
                message=f"Your complaint '{complaint.title}' has been submitted successfully."
            )

            # Notification to all Admins
            admins = User.objects.filter(admin__isnull=False)
            for admin_user in admins:
                Notification.objects.create(
                    user=admin_user,
                    notification_type='leave_status',
                    message=f"New complaint #{complaint.id} raised by {request.user.student.name}"
                )

            messages.success(request, "Complaint raised successfully.")
            return redirect('complaint_list')
    else:
        form = ComplaintForm()
    return render(request, 'raise_complaint.html', {'form': form})


@login_required(login_url='login')
def complaint_detail(request, complaint_id):
    user = request.user
    complaint = get_object_or_404(Complaint, id=complaint_id)

    if hasattr(user, 'student'):
        if complaint.student != user.student:
            return HttpResponseForbidden("Access Denied.")
    elif hasattr(user, 'teacher'):
        if complaint.student.department != user.teacher.department and complaint.assigned_to != user:
            return HttpResponseForbidden("Access Denied.")
    elif not hasattr(user, 'admin'):
        return redirect('login')

    if request.method == 'POST':
        if hasattr(user, 'admin'):
            form = ComplaintActionForm(request.POST, instance=complaint)
            if form.is_valid():
                old_status = complaint.status
                complaint = form.save(commit=False)
                
                if complaint.status == 'resolved' and old_status != 'resolved':
                    complaint.resolved_at = timezone.now()
                elif complaint.status != 'resolved':
                    complaint.resolved_at = None
                
                complaint.save()
                
                log_activity(user, "complaint_update", f"Updated complaint #{complaint.id} status to '{complaint.status}'")
                
                Notification.objects.create(
                    user=complaint.student.user,
                    notification_type='leave_status',
                    message=f"Your complaint #{complaint.id} status has been updated to '{complaint.get_status_display()}'."
                )

                if complaint.assigned_to and old_status == 'pending':
                    Notification.objects.create(
                        user=complaint.assigned_to,
                        notification_type='leave_status',
                        message=f"Complaint #{complaint.id} has been assigned to you."
                    )
                
                messages.success(request, "Complaint status and remarks updated.")
                return redirect('complaint_detail', complaint_id=complaint.id)
                
        elif hasattr(user, 'teacher'):
            form = TeacherComplaintRemarkForm(request.POST, instance=complaint)
            if form.is_valid():
                old_status = complaint.status
                complaint = form.save(commit=False)
                action = request.POST.get('action')
                if action == 'forward':
                    complaint.status = 'pending'
                    log_activity(user, "complaint_forward", f"Teacher {user.teacher.name} forwarded complaint #{complaint.id} to Admin")
                    
                    admins = User.objects.filter(admin__isnull=False)
                    for admin_user in admins:
                        Notification.objects.create(
                            user=admin_user,
                            notification_type='leave_status',
                            message=f"Teacher {user.teacher.name} forwarded complaint #{complaint.id}"
                        )
                    messages.success(request, "Complaint forwarded to Admin with remarks.")
                else:
                    if complaint.status == 'resolved' and old_status != 'resolved':
                        complaint.resolved_at = timezone.now()
                    elif complaint.status != 'resolved':
                        complaint.resolved_at = None
                        
                    log_activity(user, "complaint_remark", f"Teacher {user.teacher.name} updated remarks/status for complaint #{complaint.id}")
                    messages.success(request, "Remarks and status updated successfully.")
                
                complaint.save()
                
                if complaint.status != old_status:
                    Notification.objects.create(
                        user=complaint.student.user,
                        notification_type='leave_status',
                        message=f"Your complaint #{complaint.id} status has been updated to '{complaint.get_status_display()}' by {user.teacher.name}."
                    )
                return redirect('complaint_detail', complaint_id=complaint.id)

    admin_form = ComplaintActionForm(instance=complaint) if hasattr(user, 'admin') else None
    teacher_form = TeacherComplaintRemarkForm(instance=complaint) if hasattr(user, 'teacher') else None
    feedback_form = ComplaintFeedbackForm(instance=complaint) if hasattr(user, 'student') and complaint.status == 'resolved' else None

    timeline = []
    timeline.append({'title': 'Complaint Submitted', 'date': complaint.created_at, 'active': True})
    
    if complaint.assigned_to:
        timeline.append({'title': f'Assigned to {complaint.assigned_to.username}', 'date': complaint.updated_at if complaint.status in ['assigned', 'in_progress', 'resolved'] else None, 'active': complaint.status in ['assigned', 'in_progress', 'resolved']})
    
    if complaint.status in ['in_progress', 'resolved']:
        timeline.append({'title': 'In Progress', 'date': complaint.updated_at if complaint.status in ['in_progress', 'resolved'] else None, 'active': complaint.status in ['in_progress', 'resolved']})
        
    if complaint.status == 'resolved':
        timeline.append({'title': 'Resolved', 'date': complaint.resolved_at, 'active': True})
        if complaint.rating:
            timeline.append({'title': f'Student Feedback ({complaint.rating} Stars)', 'date': complaint.updated_at, 'active': True})
    elif complaint.status == 'rejected':
        timeline.append({'title': 'Rejected', 'date': complaint.updated_at, 'active': True})
    elif complaint.status == 'reopened':
        timeline.append({'title': 'Complaint Reopened', 'date': complaint.updated_at, 'active': True})

    return render(request, 'complaint_detail.html', {
        'complaint': complaint,
        'admin_form': admin_form,
        'teacher_form': teacher_form,
        'feedback_form': feedback_form,
        'timeline': timeline,
    })


@student_required
def reopen_complaint(request, complaint_id):
    complaint = get_object_or_404(Complaint, id=complaint_id, student=request.user.student)
    if complaint.status != 'resolved':
        messages.error(request, "Only resolved complaints can be reopened.")
        return redirect('complaint_detail', complaint_id=complaint.id)
    
    complaint.status = 'reopened'
    complaint.resolved_at = None
    complaint.save()

    log_activity(request.user, "complaint_reopen", f"Reopened complaint #{complaint.id}")

    Notification.objects.create(
        user=complaint.student.user,
        notification_type='leave_status',
        message=f"You reopened your complaint: '{complaint.title}'."
    )
    if complaint.assigned_to:
        Notification.objects.create(
            user=complaint.assigned_to,
            notification_type='leave_status',
            message=f"Complaint #{complaint.id} has been reopened by student."
        )
    else:
        admins = User.objects.filter(admin__isnull=False)
        for admin_user in admins:
            Notification.objects.create(
                user=admin_user,
                notification_type='leave_status',
                message=f"Student reopened complaint #{complaint.id}"
            )

    messages.success(request, "Complaint reopened successfully.")
    return redirect('complaint_detail', complaint_id=complaint.id)


@student_required
def submit_complaint_feedback(request, complaint_id):
    complaint = get_object_or_404(Complaint, id=complaint_id, student=request.user.student)
    if complaint.status != 'resolved':
        messages.error(request, "Feedback can only be provided for resolved complaints.")
        return redirect('complaint_detail', complaint_id=complaint.id)
        
    if request.method == 'POST':
        form = ComplaintFeedbackForm(request.POST, instance=complaint)
        if form.is_valid():
            form.save()
            log_activity(request.user, "complaint_feedback", f"Submitted feedback for complaint #{complaint.id}")
            messages.success(request, "Thank you for your feedback.")
    return redirect('complaint_detail', complaint_id=complaint.id)


@teacher_required
def forward_complaint(request, complaint_id):
    complaint = get_object_or_404(Complaint, id=complaint_id, student__department=request.user.teacher.department)
    if request.method == 'POST':
        complaint.status = 'pending'
        complaint.save()
        log_activity(request.user, "complaint_forward", f"Teacher {request.user.teacher.name} escalated complaint #{complaint.id} to Admin")
        messages.success(request, "Complaint forwarded to Administrator.")
    return redirect('complaint_detail', complaint_id=complaint.id)


@admin_required
def admin_complaint_dashboard(request):
    total = Complaint.objects.count()
    pending = Complaint.objects.filter(status='pending').count()
    assigned = Complaint.objects.filter(status='assigned').count()
    in_progress = Complaint.objects.filter(status='in_progress').count()
    resolved = Complaint.objects.filter(status='resolved').count()
    rejected = Complaint.objects.filter(status='rejected').count()
    reopened = Complaint.objects.filter(status='reopened').count()
    emergency = Complaint.objects.filter(priority='emergency').count()

    categories = [c[0] for c in Complaint.CATEGORY_CHOICES]
    category_counts = [Complaint.objects.filter(category=cat).count() for cat in categories]
    category_labels = [c[1] for c in Complaint.CATEGORY_CHOICES]

    statuses = [s[0] for s in Complaint.STATUS_CHOICES]
    status_counts = [Complaint.objects.filter(status=st).count() for st in statuses]
    status_labels = [s[1] for s in Complaint.STATUS_CHOICES]

    priorities = [p[0] for p in Complaint.PRIORITY_CHOICES]
    priority_counts = [Complaint.objects.filter(priority=pr).count() for pr in priorities]
    priority_labels = [p[1] for p in Complaint.PRIORITY_CHOICES]

    monthly_labels = []
    monthly_counts = []
    today = timezone.localdate()
    for m in range(5, -1, -1):
        target_date = today - timedelta(days=m * 30)
        month_name = target_date.strftime('%B')
        monthly_labels.append(month_name)
        monthly_counts.append(Complaint.objects.filter(created_at__month=target_date.month, created_at__year=target_date.year).count())

    dept_labels = list(Department.objects.values_list('code', flat=True))
    dept_counts = [Complaint.objects.filter(student__department__code=code).count() for code in dept_labels]

    resolved_list = Complaint.objects.filter(status='resolved', resolved_at__isnull=False)
    total_time = 0
    count_res = resolved_list.count()
    for rc in resolved_list:
        total_time += (rc.resolved_at - rc.created_at).total_seconds()
    avg_hours = round(total_time / (3600 * count_res), 1) if count_res else 0.0

    return render(request, 'admin_complaint_dashboard.html', {
        'total': total,
        'pending': pending,
        'assigned': assigned,
        'in_progress': in_progress,
        'resolved': resolved,
        'rejected': rejected,
        'reopened': reopened,
        'emergency': emergency,
        'avg_hours': avg_hours,
        'category_labels': category_labels,
        'category_counts': category_counts,
        'status_labels': status_labels,
        'status_counts': status_counts,
        'priority_labels': priority_labels,
        'priority_counts': priority_counts,
        'monthly_labels': monthly_labels,
        'monthly_counts': monthly_counts,
        'dept_labels': dept_labels,
        'dept_counts': dept_counts,
    })


def _get_filtered_complaints(request):
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    priority = request.GET.get('priority', '')
    status = request.GET.get('status', '')
    department_id = request.GET.get('department', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    complaints = Complaint.objects.all()
    if q:
        complaints = complaints.filter(
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(id__icontains=q) |
            Q(student__name__icontains=q)
        )
    if category:
        complaints = complaints.filter(category=category)
    if priority:
        complaints = complaints.filter(priority=priority)
    if status:
        complaints = complaints.filter(status=status)
    if department_id:
        complaints = complaints.filter(student__department_id=department_id)
    if date_from:
        complaints = complaints.filter(created_at__date__gte=date_from)
    if date_to:
        complaints = complaints.filter(created_at__date__lte=date_to)
        
    return complaints.order_by('-created_at')


@admin_required
def export_complaints_pdf(request):
    complaints = _get_filtered_complaints(request)
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20)
    story = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'TitleStyle', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor('#0b2545'), spaceAfter=15, alignment=1
    )
    story.append(Paragraph("COMPLAINTS REPORT", title_style))
    story.append(Paragraph(f"Generated on {timezone.now().date()}", styles['Normal']))
    story.append(Spacer(1, 15))
    
    data = [["ID", "Student", "Title", "Category", "Priority", "Status", "Date"]]
    for c in complaints:
        data.append([
            str(c.id),
            c.student.name,
            c.title[:25],
            c.get_category_display(),
            c.get_priority_display(),
            c.get_status_display(),
            str(c.created_at.date())
        ])
        
    table = Table(data, colWidths=[35, 100, 150, 75, 60, 75, 75])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0b2545')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    
    return FileResponse(buffer, as_attachment=True, filename="Complaints_Report.pdf")


@admin_required
def export_complaints_excel(request):
    complaints = _get_filtered_complaints(request)
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Complaints"
    
    header_font = Font(name='Arial', size=11, bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='0b2545', end_color='0b2545', fill_type='solid')
    align_center = Alignment(horizontal='center', vertical='center')
    
    headers = ["Complaint ID", "Student Name", "Title", "Category", "Priority", "Status", "Created Date", "Assigned To", "Remarks", "Rating"]
    for col_num, header_title in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header_title)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = align_center
        
    for row_num, c in enumerate(complaints, 2):
        ws.cell(row=row_num, column=1, value=c.id)
        ws.cell(row=row_num, column=2, value=c.student.name)
        ws.cell(row=row_num, column=3, value=c.title)
        ws.cell(row=row_num, column=4, value=c.get_category_display())
        ws.cell(row=row_num, column=5, value=c.get_priority_display())
        ws.cell(row=row_num, column=6, value=c.get_status_display())
        ws.cell(row=row_num, column=7, value=str(c.created_at.date()))
        ws.cell(row=row_num, column=8, value=c.assigned_to.username if c.assigned_to else "Unassigned")
        ws.cell(row=row_num, column=9, value=c.admin_remarks)
        ws.cell(row=row_num, column=10, value=c.rating or "")
        
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="Complaints_Report.xlsx"'
    return response


@admin_required
def export_complaints_csv(request):
    complaints = _get_filtered_complaints(request)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="Complaints_Report.csv"'
    
    writer = csv.writer(response)
    writer.writerow(["Complaint ID", "Student Name", "Title", "Category", "Priority", "Status", "Created Date", "Assigned To", "Remarks", "Rating"])
    
    for c in complaints:
        writer.writerow([
            c.id,
            c.student.name,
            c.title,
            c.get_category_display(),
            c.get_priority_display(),
            c.get_status_display(),
            str(c.created_at.date()),
            c.assigned_to.username if c.assigned_to else "Unassigned",
            c.admin_remarks,
            c.rating or ""
        ])
        
    return response
