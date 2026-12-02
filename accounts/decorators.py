from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse

# Standard login_required functionality is handled by Django's built-in decorator
# These decorators add checks for specific user types (driver or workshop)

def driver_required(function=None, redirect_field_name=REDIRECT_FIELD_NAME, login_url='login'):
    """
    Decorator for views that checks that the user is logged in and is a driver.
    Redirects to login page or shows an error if not a driver.
    """
    def check_user(user):
        if not user.is_authenticated:
            return False
        if user.is_driver:
            return True
        # If authenticated but not a driver, show message and redirect to dashboard
        messages.error(user.request, "Access Denied: This page is for drivers only.")
        return False # Will trigger redirect_to_login

    actual_decorator = user_passes_test(
        check_user,
        login_url=login_url, # Redirects here if not authenticated
        redirect_field_name=redirect_field_name
    )

    # Custom logic to redirect non-drivers to dashboard instead of login page
    def wrapper(view_func):
        decorated_view = actual_decorator(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if request.user.is_authenticated and not request.user.is_driver:
                messages.error(request, "Access Denied: This page is for drivers only.")
                return redirect('dashboard') # Redirect non-drivers to dashboard
            return decorated_view(request, *args, **kwargs)
        return _wrapped_view

    if function:
        return wrapper(function)
    return wrapper

def workshop_required(function=None, redirect_field_name=REDIRECT_FIELD_NAME, login_url='login'):
    """
    Decorator for views that checks that the user is logged in and is a workshop.
    Redirects to login page or shows an error if not a workshop.
    """
    def check_user(user):
        if not user.is_authenticated:
            return False
        if user.is_workshop:
            return True
        # If authenticated but not a workshop, show message and redirect to dashboard
        messages.error(user.request, "Access Denied: This page is for workshops only.")
        return False # Will trigger redirect_to_login

    actual_decorator = user_passes_test(
        check_user,
        login_url=login_url, # Redirects here if not authenticated
        redirect_field_name=redirect_field_name
    )

    # Custom logic to redirect non-workshops to dashboard instead of login page
    def wrapper(view_func):
        decorated_view = actual_decorator(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if request.user.is_authenticated and not request.user.is_workshop:
                messages.error(request, "Access Denied: This page is for workshops only.")
                return redirect('dashboard') # Redirect non-workshops to dashboard
            return decorated_view(request, *args, **kwargs)
        return _wrapped_view

    if function:
        return wrapper(function)
    return wrapper

