# accounts/forms.py

from django import forms
# from django.contrib.auth.models import User # User is not used here
# from .models import DriverProfile, WorkshopProfile # Removed as these models are deleted

# Removed DriverRegistrationForm and WorkshopRegistrationForm as the corresponding models were deleted
# Registration logic in views.py currently handles data directly from request.POST
# If more complex validation or form handling is needed later, 
# a new form based on the User model can be created.

