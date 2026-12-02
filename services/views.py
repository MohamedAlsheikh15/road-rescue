from django.shortcuts import render, redirect
from .models import Workshop, Request
from accounts.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from math import radians, cos, sin, asin, sqrt
from django.shortcuts import redirect, get_object_or_404


def reject_request(request, request_id):
    rescue_request = get_object_or_404(Request, id=request_id)
    rescue_request.status = 'rejected'
    rescue_request.save()
    # Redirect based on who is rejecting
    if request.user.is_workshop:
        return redirect('services:incoming_requests')
    elif request.user.is_driver:
        # Assuming drivers also have an incoming requests view
        # return redirect('services:incoming_driver_requests') # Needs implementation
        return redirect('dashboard') # Placeholder redirect
    else:
        return redirect('dashboard')


@login_required
def incoming_requests(request):
    # This view currently handles requests for workshops
    if request.user.is_workshop:
        try:
            workshop = Workshop.objects.get(user=request.user)
            requests = Request.objects.filter(workshop=workshop).order_by('-timestamp')
        except Workshop.DoesNotExist:
            messages.error(request, "No workshop profile found.")
            requests = [] # No requests if no workshop profile
        
        return render(request, 'services/incoming_requests.html', {
            'requests': requests
        })
    # Add handling for drivers viewing requests sent to them
    elif request.user.is_driver:
        # Fetch requests where this driver is the responder
        requests = Request.objects.filter(responder_driver=request.user).order_by('-timestamp')
        # We might need a different template or modify the existing one
        return render(request, 'services/incoming_requests.html', { # Reusing template for now
            'requests': requests,
            'is_driver_view': True # Flag to adjust template if needed
        })
    else:
        # Regular users shouldn't access this directly
        messages.error(request, "Access denied.")
        return redirect('dashboard')


@login_required
def my_requests(request):
    # Requests sent *by* the current user
    requests = Request.objects.filter(driver=request.user).order_by('-timestamp')
    return render(request, 'services/my_requests.html', {
        'requests': requests,
        'user': request.user,
    })


def haversine(lat1, lon1, lat2, lon2):
    # حساب المسافة بالكيلومتر بين نقطتين
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2)**2
    c = 2 * asin(sqrt(a))
    return R * c


@login_required
def nearby_workshops(request):
    try:
        lat = float(request.GET.get('lat'))
        lng = float(request.GET.get('lng'))
    except (TypeError, ValueError):
        messages.warning(request, "Location not detected. Please allow location access.")
        return render(request, 'services/nearby_workshops.html', {
            'workshops': []
        })

    workshops_with_distance = []
    # Assuming Workshop model has latitude and longitude
    for workshop in Workshop.objects.select_related('user').all(): # Use select_related for efficiency
        if workshop.latitude is not None and workshop.longitude is not None:
            distance = haversine(lat, lng, workshop.latitude, workshop.longitude)
            # Add necessary attributes for the template dynamically
            workshop_data = {
                'id': workshop.id,
                'user_id': workshop.user.id, # Pass user id if needed for chat link
                'name': workshop.name,
                'services': workshop.services,
                'rating': workshop.rating,
                'location': workshop.user.location, # Location string from User model
                'distance': distance,
                'latitude': workshop.latitude,
                'longitude': workshop.longitude,
                'user': workshop.user # Pass the user object itself
            }
            workshops_with_distance.append(workshop_data)

    # Sort workshops by distance
    sorted_workshops = sorted(workshops_with_distance, key=lambda w: w['distance'])[:20]

    return render(request, 'services/nearby_workshops.html', {
        'workshops': sorted_workshops
    })


@login_required
def send_request(request, workshop_id):
    # This function sends a request to a WORKSHOP
    if request.method == 'POST':
        lat = request.POST.get('lat', None)
        lng = request.POST.get('lng', None)

        if not lat or not lng:
            messages.warning(request, "Location coordinates are missing.")
            return redirect('services:nearby_workshops')

        workshop = get_object_or_404(Workshop, id=workshop_id)
        Request.objects.create(
            driver=request.user,
            workshop=workshop,
            status='pending',
            latitude=lat,
            longitude=lng
        )
        messages.success(request, f"Assistance request sent to workshop {workshop.name}.")
        return redirect('services:my_requests')
    return redirect('services:nearby_workshops')


@login_required
def accept_request(request, request_id):
    if request.method == 'POST':
        help_request = get_object_or_404(Request, id=request_id)
        
        # Check if the current user is the intended recipient (workshop or driver)
        is_recipient = False
        if help_request.workshop and request.user == help_request.workshop.user:
            is_recipient = True
        elif help_request.responder_driver and request.user == help_request.responder_driver:
            is_recipient = True
            
        if not is_recipient:
            messages.error(request, "You are not authorized to accept this request.")
            return redirect('dashboard') # Or appropriate redirect

        help_request.status = 'accepted'
        help_request.save()

        messages.success(request, f"You accepted the help request from {help_request.driver.username}")
        # Redirect based on user type
        if request.user.is_workshop:
             return redirect('services:incoming_requests')
        elif request.user.is_driver:
             # return redirect('services:incoming_driver_requests') # Needs implementation
             return redirect('services:incoming_requests') # Reusing for now
    
    # Redirect if not POST or other issues
    return redirect('dashboard')


@login_required
def nearby_drivers(request):
    try:
        lat = float(request.GET.get("lat"))
        lng = float(request.GET.get("lng"))
    except (TypeError, ValueError):
        messages.warning(request, "Location not detected. Please allow location access.")
        return render(request, "services/nearby_drivers.html", {
            "drivers": []
        })

    drivers_with_distance = []
    # Filter users who are drivers and have location data (latitude/longitude)
    driver_users = User.objects.filter(
        is_driver=True, 
        latitude__isnull=False, 
        longitude__isnull=False
    ).exclude(id=request.user.id)

    for driver_user in driver_users:
        distance = haversine(lat, lng, driver_user.latitude, driver_user.longitude)
        # Prepare data for the template
        driver_data = {
            'id': driver_user.id,
            'name': driver_user.first_name + ' ' + driver_user.last_name if driver_user.first_name else driver_user.username,
            'service': driver_user.service or 'General Assistance', # Use stored service or default
            'rating': driver_user.rating or 0, # Use stored rating or default
            'location': driver_user.location, # Location string from User model
            'distance': distance,
            'latitude': driver_user.latitude,
            'longitude': driver_user.longitude,
            'user': driver_user # Pass the user object itself for potential chat links etc.
        }
        drivers_with_distance.append(driver_data)

    # Sort drivers by distance
    sorted_drivers = sorted(drivers_with_distance, key=lambda d: d['distance'])[:20]

    return render(request, "services/nearby_drivers.html", {
        "drivers": sorted_drivers
    })


@login_required
def send_driver_request(request, driver_id):
    # This function sends a request to a DRIVER
    if request.method == 'POST':
        lat = request.POST.get('lat', None)
        lng = request.POST.get('lng', None)

        if not lat or not lng:
            messages.warning(request, "Location coordinates are missing.")
            return redirect('services:nearby_drivers') # Redirect back to drivers list

        responder_driver = get_object_or_404(User, id=driver_id, is_driver=True)
        
        # Create a request targeting the driver
        Request.objects.create(
            driver=request.user, # The user sending the request
            responder_driver=responder_driver, # The driver being requested
            status='pending',
            latitude=lat,
            longitude=lng
        )
        messages.success(request, f"Assistance request sent to driver {responder_driver.username}.")
        return redirect('services:my_requests') # Redirect to user's requests page
    
    return redirect('services:nearby_drivers') # Redirect if not POST

