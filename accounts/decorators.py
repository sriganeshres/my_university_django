from functools import wraps
from django.http import JsonResponse

def require_role(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({
                    "error": "You do not have permission to access this resource."
                }, status=403)
            if request.user.role not in allowed_roles:
                return JsonResponse({
                    "error": "You do not have permission to access this resource."
                }, status=403)
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator