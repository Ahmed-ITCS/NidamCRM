from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*roles):
    """Decorator to restrict views to specific roles."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            user = request.user
            if user.is_superuser:
                return view_func(request, *args, **kwargs)
            allowed = False
            for role in roles:
                if role == 'admin' and user.is_admin:
                    allowed = True
                elif role == 'manager' and user.is_manager:
                    allowed = True
                elif role == 'sales' and user.is_sales:
                    allowed = True
                elif role == 'customer' and user.role == 'customer':
                    allowed = True
            if not allowed:
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('dashboard')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
