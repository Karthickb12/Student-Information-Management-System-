from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.name


class Subject(models.Model):
    title = models.CharField(max_length=120)
    code = models.CharField(max_length=30, unique=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subjects'
    )

    def __str__(self):
        return f"{self.title} ({self.code})"


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='students'
    )
    phone = models.CharField(max_length=20, blank=True, default='')
    address = models.TextField(blank=True, default='')
    roll_number = models.CharField(max_length=50, default='TEMP-001')
    semester = models.IntegerField(choices=[(i, f"Semester {i}") for i in range(1, 9)], default=1)
    profile_photo = models.ImageField(upload_to='profiles/students/', blank=True, null=True)
    register_number = models.CharField(max_length=50, blank=True, default='')
    gender = models.CharField(max_length=15, blank=True, default='Male')
    date_of_birth = models.DateField(null=True, blank=True)
    parent_name = models.CharField(max_length=100, blank=True, default='')
    parent_phone = models.CharField(max_length=20, blank=True, default='')
    blood_group = models.CharField(max_length=10, blank=True, default='')
    admission_year = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, default='Active')
    academic_year = models.CharField(max_length=30, blank=True, default='1st Year')

    def __str__(self):
        return self.name


class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=100, blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teachers'
    )
    phone = models.CharField(max_length=20, blank=True, default='')
    address = models.TextField(blank=True, default='')
    assigned_subjects = models.ManyToManyField('Subject', blank=True, related_name='teachers')
    profile_photo = models.ImageField(upload_to='profiles/teachers/', blank=True, null=True)
    employee_id = models.CharField(max_length=50, blank=True, default='')
    qualification = models.CharField(max_length=100, blank=True, default='')
    experience = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.name


class Admin(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True, default='')
    profile_photo = models.ImageField(upload_to='profiles/admins/', blank=True, null=True)

    def __str__(self):
        return self.name


class Attendance(models.Model):
    STATUS_PRESENT = 'present'
    STATUS_ABSENT = 'absent'
    STATUS_LEAVE = 'leave'
    STATUS_CHOICES = [
        (STATUS_PRESENT, 'Present'),
        (STATUS_ABSENT, 'Absent'),
        (STATUS_LEAVE, 'Leave'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendances')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PRESENT)
    remarks = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('student', 'subject', 'date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.student} - {self.subject} - {self.date}"


class Mark(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='marks')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='marks')
    obtained_marks = models.PositiveSmallIntegerField(default=0)
    total_marks = models.PositiveSmallIntegerField(default=100)
    exam_date = models.DateField()
    grade = models.CharField(max_length=3, blank=True)
    internal_test_1 = models.PositiveSmallIntegerField(default=0)
    internal_test_2 = models.PositiveSmallIntegerField(default=0)
    assignment_marks = models.PositiveSmallIntegerField(default=0)
    semester_exam = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-exam_date']

    @property
    def percentage(self):
        if self.total_marks:
            return round((self.obtained_marks / self.total_marks) * 100, 2)
        return 0

    def save(self, *args, **kwargs):
        self.obtained_marks = (self.internal_test_1 or 0) + (self.internal_test_2 or 0) + (self.assignment_marks or 0) + (self.semester_exam or 0)
        self.total_marks = 100
        percent = (self.obtained_marks / self.total_marks) * 100
        if percent >= 90:
            self.grade = 'A+'
        elif percent >= 80:
            self.grade = 'A'
        elif percent >= 70:
            self.grade = 'B+'
        elif percent >= 60:
            self.grade = 'B'
        elif percent >= 50:
            self.grade = 'C'
        else:
            self.grade = 'F'
        super().save(*args, **kwargs)


class Assignment(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='assignments')
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='assignments')
    file = models.FileField(upload_to='assignments/')
    due_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.subject}"


class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name='submissions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='submissions')
    file = models.FileField(upload_to='submissions/')
    submitted_at = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True)
    grade = models.CharField(max_length=10, blank=True, null=True)
    feedback = models.TextField(blank=True)

    def __str__(self):
        return f"{self.student} - {self.assignment}"


class LeaveRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='leave_requests')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_PENDING)
    reviewed_by = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_leaves')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} - {self.start_date} to {self.end_date} ({self.status})"


class Notice(models.Model):
    TYPE_ANNOUNCEMENT = 'announcement'
    TYPE_DEPARTMENT = 'department'
    TYPE_CHOICES = [
        (TYPE_ANNOUNCEMENT, 'Announcement'),
        (TYPE_DEPARTMENT, 'Department Notice'),
    ]

    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    notice_type = models.CharField(max_length=15, choices=TYPE_CHOICES, default=TYPE_ANNOUNCEMENT)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Timetable(models.Model):
    DAYS_OF_WEEK = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
    ]

    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='timetables')
    semester = models.IntegerField(choices=[(i, f"Semester {i}") for i in range(1, 9)])
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE)
    day_of_week = models.CharField(max_length=15, choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()
    classroom = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.department.name} - Sem {self.semester} - {self.day_of_week} ({self.start_time}-{self.end_time})"


class Notification(models.Model):
    TYPE_CHOICES = [
        ('low_attendance', 'Low Attendance Warning'),
        ('assignment_due', 'Assignment Due Reminder'),
        ('new_notice', 'New Notice Alert'),
        ('leave_status', 'Leave Approval Notification'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.notification_type} - {self.message[:30]}"


class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100)
    details = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user} - {self.action} @ {self.timestamp}"


class Complaint(models.Model):
    CATEGORY_CLASSROOM = 'classroom'
    CATEGORY_LABORATORY = 'laboratory'
    CATEGORY_HOSTEL = 'hostel'
    CATEGORY_LIBRARY = 'library'
    CATEGORY_TRANSPORT = 'transport'
    CATEGORY_FEES = 'fees'
    CATEGORY_EXAMINATION = 'examination'
    CATEGORY_WIFI = 'wifi'
    CATEGORY_ELECTRICITY = 'electricity'
    CATEGORY_WATER = 'water'
    CATEGORY_CLEANING = 'cleaning'
    CATEGORY_OTHER = 'other'

    CATEGORY_CHOICES = [
        (CATEGORY_CLASSROOM, 'Classroom'),
        (CATEGORY_LABORATORY, 'Laboratory'),
        (CATEGORY_HOSTEL, 'Hostel'),
        (CATEGORY_LIBRARY, 'Library'),
        (CATEGORY_TRANSPORT, 'Transport'),
        (CATEGORY_FEES, 'Fees'),
        (CATEGORY_EXAMINATION, 'Examination'),
        (CATEGORY_WIFI, 'WiFi'),
        (CATEGORY_ELECTRICITY, 'Electricity'),
        (CATEGORY_WATER, 'Water'),
        (CATEGORY_CLEANING, 'Cleaning'),
        (CATEGORY_OTHER, 'Other'),
    ]

    PRIORITY_LOW = 'low'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_HIGH = 'high'
    PRIORITY_EMERGENCY = 'emergency'

    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
        (PRIORITY_EMERGENCY, 'Emergency'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_ASSIGNED = 'assigned'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_RESOLVED = 'resolved'
    STATUS_REJECTED = 'rejected'
    STATUS_REOPENED = 'reopened'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ASSIGNED, 'Assigned'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_RESOLVED, 'Resolved'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_REOPENED, 'Reopened'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='complaints')
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default=CATEGORY_OTHER)
    priority = models.CharField(max_length=15, choices=PRIORITY_CHOICES, default=PRIORITY_LOW)
    attachment = models.FileField(upload_to='complaints/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    admin_remarks = models.TextField(blank=True, default='')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_complaints')
    rating = models.PositiveSmallIntegerField(blank=True, null=True)
    feedback = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Complaint #{self.id} - {self.title[:30]}"

