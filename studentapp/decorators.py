from functools import wraps
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def role_required(role_name):
    def decorator(view_func):
        @wraps(view_func)
        @login_required(login_url='login')
        def wrapped(request, *args, **kwargs):
            if not hasattr(request.user, role_name):
                return redirect('login')
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


student_required = role_required('student')
teacher_required = role_required('teacher')
admin_required = role_required('admin')
