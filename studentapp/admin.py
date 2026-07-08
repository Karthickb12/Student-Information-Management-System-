from django.contrib import admin
from .models import (
    Admin,
    Attendance,
    Department,
    Mark,
    Student,
    Subject,
    Teacher,
    Assignment,
    Submission,
    LeaveRequest,
    Notice,
    Timetable,
    Notification,
    ActivityLog,
    Complaint,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'code', 'department')
    search_fields = ('title', 'code')
    list_filter = ('department',)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'roll_number', 'email', 'department')
    search_fields = ('name', 'roll_number', 'email')
    list_filter = ('department',)


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'department')
    search_fields = ('name', 'email')
    list_filter = ('department',)


@admin.register(Admin)
class AdminProfileAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone')
    search_fields = ('name', 'email')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'date', 'status')
    list_filter = ('status', 'subject', 'date')
    search_fields = ('student__name', 'subject__title')


@admin.register(Mark)
class MarkAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'obtained_marks', 'total_marks', 'grade', 'exam_date')
    list_filter = ('subject', 'grade', 'exam_date')
    search_fields = ('student__name', 'subject__title')


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'teacher', 'due_date', 'created_at')
    list_filter = ('subject', 'teacher', 'due_date')
    search_fields = ('title', 'description')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('student', 'assignment', 'submitted_at', 'grade')
    list_filter = ('assignment', 'grade')
    search_fields = ('student__name', 'assignment__title')


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('student', 'start_date', 'end_date', 'status', 'reviewed_by')
    list_filter = ('status', 'start_date', 'end_date')
    search_fields = ('student__name', 'reason')


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'notice_type', 'author', 'created_at')
    list_filter = ('notice_type', 'created_at')
    search_fields = ('title', 'content')


@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ('department', 'semester', 'subject', 'teacher', 'day_of_week', 'start_time', 'end_time', 'classroom')
    list_filter = ('department', 'semester', 'day_of_week')
    search_fields = ('classroom', 'subject__title')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'message', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('user__username', 'message')


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'details', 'timestamp')
    list_filter = ('action', 'timestamp')
    search_fields = ('user__username', 'details')


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'title', 'category', 'priority', 'status', 'assigned_to', 'rating', 'created_at')
    list_filter = ('category', 'priority', 'status', 'created_at')
    search_fields = ('student__name', 'title', 'description', 'id')
    raw_id_fields = ('student', 'assigned_to')

