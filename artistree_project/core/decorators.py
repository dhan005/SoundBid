from django.shortcuts import redirect
from functools import wraps

def musician_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if hasattr(request.user, "musician"):
            return view_func(request, *args, **kwargs)
        return redirect("home")
    return _wrapped

def vendor_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if hasattr(request.user, "vendor"):
            return view_func(request, *args, **kwargs)
        return redirect("home")
    return _wrapped
