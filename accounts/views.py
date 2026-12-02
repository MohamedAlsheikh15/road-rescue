from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import User
from services.models import Request
from chat.models import Message
from services.models import Workshop
from django.contrib.auth.forms import UserCreationForm # Import standard form for potential use
# from .forms import DriverRegistrationForm, WorkshopRegistrationForm # Removed: These forms were deleted as models changed


def home(request):
    return render(request, 'accounts/home.html')


def login_view(request):
    if request.user.is_authenticated:
        messages.info(request, "You are already logged in.")
        return redirect('dashboard')
        
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {username}!")
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
            # Pass the username back to the template to pre-fill the form
            return render(request, 'accounts/login.html', { 'submitted_username': username })
    return render(request, 'accounts/login.html')


def register_view(request):
    # If user is already logged in, redirect them
    if request.user.is_authenticated:
        messages.info(request, "You are already logged in. Logout first if you want to create a new account.")
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user_type = request.POST.get('user_type')

        # Check if username already exists
        if User.objects.filter(username=username).exists():
            # More helpful message suggesting login
            messages.error(request, f"An account with the username '{username}' already exists. Did you mean to log in?")
            # Pass back submitted data to pre-fill the form
            form_data = request.POST.copy()
            form_data.pop('password', None) # Don't pass back password
            return render(request, 'accounts/register.html', {'form_data': form_data})

        # Basic validation (add more robust validation using Django Forms later if needed)
        if not username or not password or not user_type:
            messages.error(request, "Please fill in all required fields.")
            form_data = request.POST.copy()
            form_data.pop('password', None)
            return render(request, 'accounts/register.html', {'form_data': form_data})

        # Create the user
        try:
            user = User.objects.create_user(username=username, password=password)

            if user_type == 'driver':
                user.is_driver = True
                # Retrieve location from POST data if available, otherwise use default from CSV import later
                user.location = request.POST.get('location', '') 
                user.save()
                messages.success(request, f"Driver account '{username}' created successfully! You are now logged in.")

            elif user_type == 'workshop':
                workshop_name = request.POST.get('workshop_name')
                workshop_services = request.POST.get('workshop_services')
                latitude_str = request.POST.get('latitude')
                longitude_str = request.POST.get('longitude')
                location_str = request.POST.get('location', '') # Workshop location text

                # Basic validation for workshop fields
                if not workshop_name or not workshop_services or not latitude_str or not longitude_str:
                    # Clean up partially created user if workshop details are missing
                    user.delete()
                    messages.error(request, "Workshop name, services, and location (coordinates) are required for workshop accounts.")
                    form_data = request.POST.copy()
                    form_data.pop('password', None)
                    return render(request, 'accounts/register.html', {'form_data': form_data})
                
                try:
                    latitude = float(latitude_str)
                    longitude = float(longitude_str)
                except (ValueError, TypeError):
                    user.delete()
                    messages.error(request, "Invalid latitude or longitude provided.")
                    form_data = request.POST.copy()
                    form_data.pop('password', None)
                    return render(request, 'accounts/register.html', {'form_data': form_data})


                user.is_workshop = True
                user.location = location_str # Save text location to user model
                user.save()

                # Create Workshop profile (using services.models.Workshop)
                Workshop.objects.create(
                    user=user,
                    name=workshop_name,
                    services=workshop_services,
                    latitude=latitude,
                    longitude=longitude,
                    rating=0 # Default rating for new workshops
                )
                messages.success(request, f"Workshop account '{username}' created successfully! You are now logged in.")

            else:
                # Invalid user type - should not happen with select field, but good practice
                user.delete() # Clean up
                messages.error(request, "Invalid account type selected.")
                form_data = request.POST.copy()
                form_data.pop('password', None)
                return render(request, 'accounts/register.html', {'form_data': form_data})

            # Log the user in after successful registration
            login(request, user)
            return redirect('dashboard')

        except Exception as e:
            # Catch potential errors during user/workshop creation
            messages.error(request, f"An error occurred during registration: {e}")
            form_data = request.POST.copy()
            form_data.pop('password', None)
            return render(request, 'accounts/register.html', {'form_data': form_data})

    # For GET request, render the empty form
    return render(request, 'accounts/register.html')


@login_required
def dashboard(request):
    # Fetch unread message count
    unread_count = Message.objects.filter(receiver=request.user, is_read=False).count()
    
    # Store notifications in a list to display them all
    user_notifications = []
    if unread_count > 0:
        user_notifications.append({'type': 'info', 'text': f"You have {unread_count} unread message(s)."})

    # Check for accepted requests for drivers (only show once or manage state)
    if request.user.is_driver:
        # This simple check might show the message repeatedly. 
        # A more robust solution would involve a notification model or session flags.
        accepted_requests = Request.objects.filter(driver=request.user, status='accepted') # Consider adding a 'notified' flag to Request model
        if accepted_requests.exists():
            user_notifications.append({'type': 'success', 'text': "One of your requests was accepted! Check your chats."}) 
            # Ideally, mark the request as notified here
    
    # Pass notifications to the template
    context = {
        'user_notifications': user_notifications
    }
    return render(request, 'accounts/dashboard.html', context)


@login_required
def logout_view(request):
    username = request.user.username
    logout(request)
    messages.success(request, f"You have been successfully logged out, {username}.")
    return redirect('home')

def about(request):
    # This view seems unused based on previous steps, consider removing or creating accounts/about.html
    # return render(request, 'accounts/about.html') 
    # For now, redirect to home#about if it exists
    from django.urls import reverse
    return redirect(reverse('home') + '#about')

