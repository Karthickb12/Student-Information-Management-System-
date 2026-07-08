import random
from datetime import date, datetime, timedelta
from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth.models import User
from django.utils import timezone

try:
    from faker import Faker
except ImportError:
    raise ImportError("Please run 'pip install Faker' to install the Faker package before running this command.")

from studentapp.models import (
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
)

# Initialize Faker with English (India) locale for realistic Indian names and addresses
fake = Faker('en_IN')

class Command(BaseCommand):
    help = 'Seeds the database with 5 departments, 20 classrooms, 400 students, 20 teachers, 80 subjects, and related academic records.'

    def handle(self, *args, **kwargs):
        self.stdout.write("Starting database seeding process...")

        # Wrap everything in a transaction block
        with transaction.atomic():
            self.stdout.write("Cleaning existing records from the database...")
            ActivityLog.objects.all().delete()
            Notification.objects.all().delete()
            Submission.objects.all().delete()
            Assignment.objects.all().delete()
            LeaveRequest.objects.all().delete()
            Timetable.objects.all().delete()
            Notice.objects.all().delete()
            Mark.objects.all().delete()
            Attendance.objects.all().delete()
            Student.objects.all().delete()
            Teacher.objects.all().delete()
            Admin.objects.all().delete()
            Subject.objects.all().delete()
            Department.objects.all().delete()
            # Clear all non-superuser accounts
            User.objects.filter(is_superuser=False).delete()

            # -------------------------------------------------------------
            # 1. Departments Creation
            # -------------------------------------------------------------
            self.stdout.write("Seeding Departments...")
            dept_details = [
                {"name": "Information Technology", "code": "IT"},
                {"name": "Computer Science Engineering", "code": "CSE"},
                {"name": "Electronics and Communication Engineering", "code": "ECE"},
                {"name": "Mechanical Engineering", "code": "MECH"},
                {"name": "Civil Engineering", "code": "CIVIL"},
            ]
            departments = {}
            for d in dept_details:
                departments[d["code"]] = Department.objects.create(name=d["name"], code=d["code"])

            # -------------------------------------------------------------
            # 2. Classrooms/Academic Year Config
            # -------------------------------------------------------------
            # 5 departments * 4 Years = 20 Classrooms
            years_config = [
                {"name": "1st Year", "semester": 1, "admission_year": 2025},
                {"name": "2nd Year", "semester": 3, "admission_year": 2024},
                {"name": "3rd Year", "semester": 5, "admission_year": 2023},
                {"name": "4th Year", "semester": 7, "admission_year": 2022},
            ]

            # -------------------------------------------------------------
            # 3. Teachers Creation (20 Teachers, 4 per Department)
            # -------------------------------------------------------------
            self.stdout.write("Seeding Teachers...")
            teachers_by_dept = {code: [] for code in departments.keys()}
            teachers_list = []
            
            qualification_pool = ["M.Tech, Ph.D. in Engineering", "M.E., Ph.D. Scholar", "M.Sc., Ph.D.", "M.Tech, M.S. (Research)"]
            
            teacher_global_counter = 1
            for code, dept in departments.items():
                for idx in range(1, 5):
                    username = f"teacher_{code.lower()}_{idx}"
                    t_user = User.objects.create_user(
                        username=username,
                        password="password123",
                        email=f"teacher.{username}@university.edu"
                    )
                    
                    employee_id = f"EMP{code}{100 + idx}"
                    name = fake.name()
                    experience = random.randint(3, 25)
                    qualification = random.choice(qualification_pool)
                    
                    teacher = Teacher.objects.create(
                        user=t_user,
                        name=name,
                        email=t_user.email,
                        phone=f"+91 {random.randint(6, 9)}{random.randint(10000000, 99999999)}",
                        qualification=qualification,
                        experience=experience,
                        department=dept,
                        employee_id=employee_id
                    )
                    teachers_by_dept[code].append(teacher)
                    teachers_list.append(teacher)
                    teacher_global_counter += 1

            # -------------------------------------------------------------
            # 3.5 Admin Creation
            # -------------------------------------------------------------
            self.stdout.write("Creating Admin Profile...")
            admin_user = User.objects.create_user(
                username="admin1",
                password="password123",
                email="admin1@sms.com"
            )
            Admin.objects.create(
                user=admin_user,
                name="Principal Office",
                email="admin1@sms.com",
                phone="+91 9999999999"
            )

            # -------------------------------------------------------------
            # 4. Subjects Configuration (80 subjects, 4 per Classroom)
            # -------------------------------------------------------------
            self.stdout.write("Seeding Subjects and assigning teachers...")
            subjects_config = {
                "IT": {
                    "1st Year": ["Mathematics I", "Programming in C", "Digital Principles", "Technical English"],
                    "2nd Year": ["Data Structures", "Relational DBMS", "Operating Systems", "Computer Networks"],
                    "3rd Year": ["Software Engineering", "Web Programming", "Cryptography & Security", "Mobile Computing"],
                    "4th Year": ["Cloud Infrastructure", "Big Data Analytics", "Internet of Things", "Information Retrieval"]
                },
                "CSE": {
                    "1st Year": ["Linear Algebra", "Python Programming", "Physics for Computing", "Professional Communication"],
                    "2nd Year": ["Object Oriented Coding", "Computer Architecture", "Database Design Systems", "Theory of Automata"],
                    "3rd Year": ["Design of Algorithms", "Artificial Intelligence", "Compiler Construction", "Web Technologies"],
                    "4th Year": ["Machine Learning", "Cyber Security", "Distributed Networks", "Deep Learning Models"]
                },
                "ECE": {
                    "1st Year": ["Vector Calculus", "Basic Electrical Engineering", "Engineering Chemistry", "English Communication"],
                    "2nd Year": ["Semiconductor Devices", "Electric Circuit Theory", "Signals & Systems", "Analog Circuits"],
                    "3rd Year": ["Microcontroller Systems", "Digital Signal Processing", "Electromagnetic Theory", "VLSI Design"],
                    "4th Year": ["Wireless Networks", "Optical Fiber Systems", "Embedded Architectures", "Satellite Communication"]
                },
                "MECH": {
                    "1st Year": ["Differential Equations", "Engineering Graphics", "Applied Chemistry", "General English"],
                    "2nd Year": ["Mechanics of Solids", "Thermal Engineering", "Fluid Machinery", "Kinematics of Machines"],
                    "3rd Year": ["Heat & Mass Transfer", "Design of Machine Elements", "Dynamics of Machines", "Engineering Metrology"],
                    "4th Year": ["CAD/CAM Systems", "Power Plant Engineering", "Mechatronics Systems", "Automobile Engineering"]
                },
                "CIVIL": {
                    "1st Year": ["Engineering Mathematics I", "Engineering Mechanics", "Environmental Sciences", "Communicative English"],
                    "2nd Year": ["Basic Surveying", "Solid Mechanics", "Fluid Mechanics & Hydraulics", "Concrete Technology"],
                    "3rd Year": ["Structural Analysis", "Geotechnical Engineering", "Transportation Engineering", "Environmental Engineering"],
                    "4th Year": ["Steel Structure Design", "Foundation Engineering", "Water Resources Management", "Construction Planning"]
                }
            }

            subjects_by_classroom = {}
            all_subjects_list = []
            
            # Map subjects to classroom keys, and link to teachers
            for code, dept in departments.items():
                dept_teachers = teachers_by_dept[code]
                for yr_idx, yr in enumerate(years_config):
                    classroom_key = f"{code}_{yr['name']}"
                    subjects_by_classroom[classroom_key] = []
                    
                    sub_names = subjects_config[code][yr["name"]]
                    for sub_idx, sub_name in enumerate(sub_names):
                        sub_code = f"{code}{yr['semester']}{10 + sub_idx}"
                        
                        subject = Subject.objects.create(
                            title=sub_name,
                            code=sub_code,
                            department=dept
                        )
                        
                        # Evenly distribute subject teaching to the 4 teachers in this dept
                        teacher_assigned = dept_teachers[sub_idx % len(dept_teachers)]
                        teacher_assigned.assigned_subjects.add(subject)
                        
                        subjects_by_classroom[classroom_key].append(subject)
                        all_subjects_list.append(subject)

            # -------------------------------------------------------------
            # 5. Students Seeding (400 Students, 20 per Classroom)
            # -------------------------------------------------------------
            self.stdout.write("Seeding 400 Students...")
            students_list = []
            student_global_counter = 1
            
            blood_groups = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
            genders = ["Male", "Female"]
            
            for code, dept in departments.items():
                for yr in years_config:
                    classroom_key = f"{code}_{yr['name']}"
                    
                    for idx in range(1, 21):
                        roll_number = f"{code}24{idx:03d}"
                        register_number = f"31222410{random.randint(10, 99)}{idx:03d}"
                        username = f"{code.lower()}_std_{yr['semester']}_{idx:02d}"
                        
                        s_user = User.objects.create_user(
                            username=username,
                            password="password123",
                            email=f"{username}@university.edu"
                        )
                        
                        gender = random.choice(genders)
                        parent_last_name = fake.last_name()
                        student_last_name = parent_last_name
                        student_first_name = fake.first_name_male() if gender == "Male" else fake.first_name_female()
                        full_name = f"{student_first_name} {student_last_name}"
                        
                        # Indian Parent Names
                        parent_name = f"{fake.first_name_male()} {parent_last_name}"
                        
                        dob = fake.date_of_birth(minimum_age=17, maximum_age=23)
                        address = fake.address().replace("\n", ", ")
                        
                        student = Student.objects.create(
                            user=s_user,
                            name=full_name,
                            email=s_user.email,
                            department=dept,
                            phone=f"+91 {random.randint(6, 9)}{random.randint(10000000, 99999999)}",
                            address=address,
                            roll_number=roll_number,
                            semester=yr["semester"],
                            register_number=register_number,
                            gender=gender,
                            date_of_birth=dob,
                            parent_name=parent_name,
                            parent_phone=f"+91 {random.randint(6, 9)}{random.randint(10000000, 99999999)}",
                            blood_group=random.choice(blood_groups),
                            admission_year=yr["admission_year"],
                            status="Active",
                            academic_year=yr["name"]
                        )
                        students_list.append(student)
                        student_global_counter += 1

            # -------------------------------------------------------------
            # 6. Attendance Seeding (90 days history, total ~36,000+ records)
            # -------------------------------------------------------------
            self.stdout.write("Seeding Attendance history (last 90 days, bulk inserting)...")
            attendance_to_create = []
            today = timezone.localdate()
            
            # Generate calendar dates for last 90 days
            dates_list = []
            for d in range(90):
                check_date = today - timedelta(days=d)
                # Skip Sundays (standard academic holiday)
                if check_date.weekday() != 6:
                    dates_list.append(check_date)
            
            # Build list of attendances
            for student in students_list:
                classroom_key = f"{student.department.code}_{student.academic_year}"
                classroom_subjects = subjects_by_classroom[classroom_key]
                
                # Check status lists (Present: 85%, Absent: 10%, Late: 5%)
                status_choices = ['present'] * 85 + ['absent'] * 10 + ['leave'] * 5
                
                for check_date in dates_list:
                    for subject in classroom_subjects:
                        status = random.choice(status_choices)
                        remarks = "Scheduled class hour" if status == 'present' else "Absent without leave"
                        if status == 'leave':
                            remarks = "Medical leave approved"
                            
                        attendance_to_create.append(
                            Attendance(
                                student=student,
                                subject=subject,
                                date=check_date,
                                status=status,
                                remarks=remarks
                            )
                        )

            # Bulk insert attendance in chunks of 5000
            total_attendance_seeded = 0
            chunk_size = 5000
            for i in range(0, len(attendance_to_create), chunk_size):
                chunk = attendance_to_create[i:i + chunk_size]
                Attendance.objects.bulk_create(chunk)
                total_attendance_seeded += len(chunk)
            self.stdout.write(f"Seeded {total_attendance_seeded} Attendance records successfully.")

            # -------------------------------------------------------------
            # 7. Marks Seeding (1,600+ Marks Records)
            # -------------------------------------------------------------
            self.stdout.write("Seeding Exam & Class Marks (1,600+ entries)...")
            marks_to_create = []
            
            for student in students_list:
                classroom_key = f"{student.department.code}_{student.academic_year}"
                classroom_subjects = subjects_by_classroom[classroom_key]
                
                for subject in classroom_subjects:
                    # Distribute realistic grades (average around B/A)
                    it1 = random.randint(11, 20)
                    it2 = random.randint(10, 20)
                    assign = random.randint(6, 10)
                    sem_exam = random.randint(22, 50)
                    
                    total = it1 + it2 + assign + sem_exam
                    percent = total # total maximum is 100
                    
                    if percent >= 90:
                        grade = 'A+'
                    elif percent >= 80:
                        grade = 'A'
                    elif percent >= 70:
                        grade = 'B+'
                    elif percent >= 60:
                        grade = 'B'
                    elif percent >= 50:
                        grade = 'C'
                    else:
                        grade = 'F'
                        
                    marks_to_create.append(
                        Mark(
                            student=student,
                            subject=subject,
                            exam_date=today - timedelta(days=12),
                            internal_test_1=it1,
                            internal_test_2=it2,
                            assignment_marks=assign,
                            semester_exam=sem_exam,
                            obtained_marks=total,
                            total_marks=100,
                            grade=grade
                        )
                    )
            
            Mark.objects.bulk_create(marks_to_create)
            self.stdout.write(f"Seeded {len(marks_to_create)} Marks records.")

            # -------------------------------------------------------------
            # 8. Timetable Seeding (Weekly Schedule)
            # -------------------------------------------------------------
            self.stdout.write("Seeding Weekly Class Timetables...")
            timetable_slots = [
                {"start": "09:00:00", "end": "10:30:00", "room": "LH-101"},
                {"start": "10:45:00", "end": "12:15:00", "room": "LH-102"},
                {"start": "13:30:00", "end": "15:00:00", "room": "LH-201"},
                {"start": "15:15:00", "end": "16:45:00", "room": "LH-202"},
            ]
            
            days_of_week = ["monday", "tuesday", "wednesday", "thursday", "friday"]
            timetable_to_create = []
            
            for code, dept in departments.items():
                for yr in years_config:
                    classroom_key = f"{code}_{yr['name']}"
                    classroom_subjects = subjects_by_classroom[classroom_key]
                    
                    for day in days_of_week:
                        for idx, slot in enumerate(timetable_slots):
                            # Assign subjects to days of week/hours
                            subject = classroom_subjects[(idx + days_of_week.index(day)) % len(classroom_subjects)]
                            # Fetch assigned teacher
                            teacher = subject.teachers.first() or teachers_list[0]
                            
                            timetable_to_create.append(
                                Timetable(
                                    department=dept,
                                    semester=yr["semester"],
                                    subject=subject,
                                    teacher=teacher,
                                    day_of_week=day,
                                    start_time=slot["start"],
                                    end_time=slot["end"],
                                    classroom=f"{code}-{slot['room']}"
                                )
                            )
            
            Timetable.objects.bulk_create(timetable_to_create)
            self.stdout.write(f"Seeded {len(timetable_to_create)} Timetable slots.")

            # -------------------------------------------------------------
            # 9. Assignments & Submissions Seeding (30 Assignments + Submissions)
            # -------------------------------------------------------------
            self.stdout.write("Seeding 30 Assignments & Submissions...")
            assignments_to_create = []
            
            assignment_titles = [
                "Problem Sheet 1 - Foundations", "Implementation Project", "Case Study Analysis",
                "Lab Manual Exercise 2", "Mini-Project Deliverable", "Research Review Paper"
            ]
            
            for i in range(1, 31):
                subject = random.choice(all_subjects_list)
                teacher = subject.teachers.first() or teachers_list[0]
                
                due_date = timezone.now() + timedelta(days=random.randint(-10, 10))
                title = f"{random.choice(assignment_titles)} ({subject.code})"
                description = f"Complete the core components outlined in chapter {random.randint(1,5)}. Submit your files in PDF format by the deadline."
                
                assignments_to_create.append(
                    Assignment(
                        title=title,
                        description=description,
                        subject=subject,
                        teacher=teacher,
                        due_date=due_date
                    )
                )
            
            # Save assignments individually to get IDs
            created_assignments = []
            for assign in assignments_to_create:
                assign.save()
                created_assignments.append(assign)
                
            # Generate submissions for students in the class
            submissions_to_create = []
            grade_pool = ["A+", "A", "B+", "B", "C", "F"]
            feedback_pool = ["Well structured and correct.", "Good explanation, but formatting can improve.", "Incomplete answers in part B.", "Outstanding execution."]
            
            for assign in created_assignments:
                # Find students of the department and semester
                target_students = Student.objects.filter(
                    department=assign.subject.department,
                    semester=(assign.subject.code[2:-2]) if assign.subject.code[2:-2].isdigit() else 1
                )
                if not target_students.exists():
                    target_students = Student.objects.filter(department=assign.subject.department)[:15]
                
                for student in target_students:
                    # 70% submission rate
                    if random.random() < 0.70:
                        is_graded = assign.due_date < timezone.now()
                        grade = random.choice(grade_pool) if is_graded else None
                        feedback = random.choice(feedback_pool) if is_graded else ""
                        
                        submissions_to_create.append(
                            Submission(
                                assignment=assign,
                                student=student,
                                file="submissions/mock_doc.pdf",
                                remarks="Draft document",
                                grade=grade,
                                feedback=feedback
                            )
                        )
            
            Submission.objects.bulk_create(submissions_to_create)
            self.stdout.write(f"Seeded {len(submissions_to_create)} Student assignment submissions.")

            # -------------------------------------------------------------
            # 10. Leave Requests (200 requests)
            # -------------------------------------------------------------
            self.stdout.write("Seeding 200 Leave Requests...")
            leaves_to_create = []
            leave_reasons = ["Medical checkup", "Severe cold and fever", "Family emergency at home", "Attending sister wedding ceremony", "Going to native town"]
            statuses = [LeaveRequest.STATUS_APPROVED, LeaveRequest.STATUS_REJECTED, LeaveRequest.STATUS_PENDING]
            
            for _ in range(200):
                student = random.choice(students_list)
                start_offset = random.randint(-15, 15)
                duration = random.randint(1, 4)
                
                start_date = today + timedelta(days=start_offset)
                end_date = start_date + timedelta(days=duration)
                
                status = random.choice(statuses)
                reviewed_by = None
                if status != LeaveRequest.STATUS_PENDING:
                    # Reviewed by a teacher in their department
                    dept_teachers = teachers_by_dept[student.department.code]
                    reviewed_by = random.choice(dept_teachers)
                    
                leaves_to_create.append(
                    LeaveRequest(
                        student=student,
                        reason=random.choice(leave_reasons),
                        start_date=start_date,
                        end_date=end_date,
                        status=status,
                        reviewed_by=reviewed_by
                    )
                )
            
            LeaveRequest.objects.bulk_create(leaves_to_create)
            self.stdout.write("Seeded 200 Leave Requests.")

            # -------------------------------------------------------------
            # 11. Notice Board Seeding (20 notices)
            # -------------------------------------------------------------
            self.stdout.write("Seeding 20 Notice Bulletins...")
            notice_types = [Notice.TYPE_ANNOUNCEMENT, Notice.TYPE_DEPARTMENT]
            admin_user_profile = User.objects.filter(username="admin1").first()
            if not admin_user_profile:
                admin_user_profile = User.objects.filter(is_superuser=True).first()
            if not admin_user_profile:
                admin_user_profile = User.objects.first()
            
            notices_pool = [
                ("Annual Inter-College Symposium", "Registration details for the annual symposium are out. Reach the student coordinators."),
                ("Internal Test Circular", "Calculations and syllabus for test-2 have been updated. Refer to departmental notice board."),
                ("Hostel Rules Clarification", "Curfew hours and mess timings updated. Strict compliance required."),
                ("Scholarship Application Deadline", "Last date for scholarship submission extended. Turn in files by Friday."),
                ("National Holiday Declaration", "College remains closed this Saturday on account of national holiday."),
                ("Workshop on Generative AI", "Join the interactive workshop in CSE seminar hall. Seating is limited."),
            ]
            
            for i in range(20):
                title, content = random.choice(notices_pool)
                notice_type = random.choice(notice_types)
                
                # Link notice to a random department if it is department type
                dept = random.choice(list(departments.values())) if notice_type == Notice.TYPE_DEPARTMENT else None
                
                Notice.objects.create(
                    title=f"{title} #{i+1}",
                    content=content,
                    author=admin_user_profile,
                    notice_type=notice_type,
                    department=dept
                )
            self.stdout.write("Seeded 20 Notices.")

            # -------------------------------------------------------------
            # 12. Notifications Seeding (500 Notifications)
            # -------------------------------------------------------------
            self.stdout.write("Seeding 500 Inbox Notifications...")
            notifications_to_create = []
            notif_messages = [
                "Assignment deadline approaching.",
                "Leave application status updated.",
                "New exam circular uploaded.",
                "Semester test scores published.",
                "Your weekly attendance falls below 75% thresholds."
            ]
            
            for _ in range(500):
                student = random.choice(students_list)
                notifications_to_create.append(
                    Notification(
                        user=student.user,
                        notification_type=random.choice(["assignment_due", "low_attendance", "notice_board", "leave_request", "marks_published"]),
                        message=random.choice(notif_messages),
                        is_read=random.choice([True, False])
                    )
                )
            
            Notification.objects.bulk_create(notifications_to_create)
            self.stdout.write("Seeded 500 Notifications.")

            # -------------------------------------------------------------
            # 13. Activity Logs Seeding (5000 Logs)
            # -------------------------------------------------------------
            self.stdout.write("Seeding 5000 Activity Logs...")
            logs_to_create = []
            actions = ["login", "logout", "attendance_update", "marks_update", "student_edit", "teacher_edit", "assignment_upload"]
            
            # Combine all users
            all_users = [s.user for s in students_list] + [t.user for t in teachers_list]
            if admin_user_profile:
                all_users.append(admin_user_profile)
                
            for _ in range(5000):
                user = random.choice(all_users)
                action = random.choice(actions)
                logs_to_create.append(
                    ActivityLog(
                        user=user,
                        action=action,
                        details=f"Performed action {action} during session check.",
                        timestamp=timezone.now() - timedelta(days=random.randint(0, 45))
                    )
                )
            
            ActivityLog.objects.bulk_create(logs_to_create)
            self.stdout.write("Seeded 5000 Activity Logs.")

        # Print final execution report
        self.stdout.write("\n" + "="*50)
        self.stdout.write("Departments Created: 5")
        self.stdout.write("Teachers Created: 20")
        self.stdout.write("Classrooms Created: 20")
        self.stdout.write("Subjects Created: 80")
        self.stdout.write("Students Created: 400")
        self.stdout.write(f"Attendance Records Created: {total_attendance_seeded:,}")
        self.stdout.write(f"Marks Created: {len(marks_to_create):,}")
        self.stdout.write("Assignments Created: 30")
        self.stdout.write("Leave Requests Created: 200")
        self.stdout.write("Notices Created: 20")
        self.stdout.write("Notifications Created: 500")
        self.stdout.write("Activity Logs Created: 5000")
        self.stdout.write("="*50)
        self.stdout.write(self.style.SUCCESS("Database Successfully Seeded."))
