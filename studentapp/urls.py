from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('students/', views.home, name='home'),
    path('delete/', views.delete_student, name='delete_student'),
    path('delete-student/<int:student_id>/', views.delete_student, name='delete_student_admin'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Dashboards
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    path('teacher-dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    
    # Profiles & Passwords
    path('profile/', views.profile_view, name='profile'),
    path('profile/password/', views.change_password_view, name='change_password'),
    
    # Notifications
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:notif_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    
    # Attendance
    path('teacher-attendance/', views.teacher_attendance, name='teacher_attendance'),
    path('student-attendance/', views.student_attendance, name='student_attendance'),
    path('admin-attendance-report/', views.admin_attendance_report, name='admin_attendance_report'),
    
    # Marks
    path('student-marks/', views.student_marks, name='student_marks'),
    path('teacher-marks/', views.teacher_marks, name='teacher_marks'),
    path('admin-marks/', views.admin_marks, name='admin_marks'),
    
    # Course & Department Management
    path('departments/', views.admin_departments, name='admin_departments'),
    path('subjects/', views.admin_subjects, name='admin_subjects'),
    
    # Timetables
    path('timetable/', views.view_timetable, name='view_timetable'),
    path('timetable/manage/', views.admin_timetable, name='admin_timetable'),
    path('timetable/delete/<int:slot_id>/', views.delete_timetable_slot, name='delete_timetable_slot'),
    
    # Assignments & Submissions
    path('assignments/', views.student_assignments, name='student_assignments'),
    path('assignments/manage/', views.manage_assignments, name='manage_assignments'),
    path('assignments/<int:assign_id>/submit/', views.submit_assignment, name='submit_assignment'),
    path('assignments/<int:assign_id>/submissions/', views.view_submissions, name='view_submissions'),
    path('submissions/<int:sub_id>/grade/', views.grade_submission, name='grade_submission'),
    
    # Leave Management
    path('leaves/', views.student_leaves, name='student_leaves'),
    path('leaves/manage/', views.manage_leaves, name='manage_leaves'),
    path('leaves/<int:leave_id>/<str:action>/', views.review_leave, name='review_leave'),
    path('leaves/delete/<int:leave_id>/', views.delete_leave, name='delete_leave'),
    
    # Notice Board
    path('notices/', views.view_notices, name='view_notices'),
    path('notices/create/', views.create_notice, name='create_notice'),
    
    # Search / Students listing for Teachers
    path('teacher-students/', views.teacher_students, name='teacher_students'),
    path('edit-student/<int:student_id>/', views.edit_student, name='edit_student'),
    path('edit-teacher/<int:teacher_id>/', views.edit_teacher, name='edit_teacher'),
    
    # Reports & Downloads
    path('admin-reports/', views.admin_reports, name='admin_reports'),
    path('reports/student-report-card/<int:student_id>/pdf/', views.export_student_pdf, name='export_student_pdf'),
    path('reports/export-csv/<str:report_type>/', views.export_report_csv, name='export_report_csv'),
    path('reports/export-excel/<str:report_type>/', views.export_report_excel, name='export_report_excel'),

    # Complaint System URLs
    path('complaints/', views.complaint_list, name='complaint_list'),
    path('complaints/raise/', views.raise_complaint, name='raise_complaint'),
    path('complaints/<int:complaint_id>/', views.complaint_detail, name='complaint_detail'),
    path('complaints/<int:complaint_id>/reopen/', views.reopen_complaint, name='reopen_complaint'),
    path('complaints/<int:complaint_id>/feedback/', views.submit_complaint_feedback, name='submit_complaint_feedback'),
    path('complaints/<int:complaint_id>/forward/', views.forward_complaint, name='forward_complaint'),
    path('admin-dashboard/complaints/', views.admin_complaint_dashboard, name='admin_complaint_dashboard'),
    path('complaints/export/pdf/', views.export_complaints_pdf, name='export_complaints_pdf'),
    path('complaints/export/excel/', views.export_complaints_excel, name='export_complaints_excel'),
    path('complaints/export/csv/', views.export_complaints_csv, name='export_complaints_csv'),
]