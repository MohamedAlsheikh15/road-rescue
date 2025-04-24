from django.shortcuts import render, redirect
from .models import Workshop, Request
from accounts.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from math import radians, cos, sin, asin, sqrt



@login_required
def incoming_requests(request):
    if request.user.is_workshop:
        try:
            workshop = Workshop.objects.get(user=request.user)
        except Workshop.DoesNotExist:
            messages.error(request, "No workshop profile found.")
            return redirect('dashboard')

        requests = Request.objects.filter(workshop=workshop).order_by('-timestamp')
        return render(request, 'services/incoming_requests.html', {
            'requests': requests
        })
    else:
        return redirect('dashboard')


@login_required
def my_requests(request):
    requests = Request.objects.filter(driver=request.user).order_by('-timestamp')
    return render(request, 'services/my_requests.html', {
        'requests': requests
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
        # لو الإحداثيات مش موجودة، نعرض رسالة أو ورش فاضية
        messages.warning(request, "Location not detected. Please allow location access.")
        return render(request, 'services/nearby_workshops.html', {
            'workshops': []
        })

    workshops_with_distance = []
    for workshop in Workshop.objects.all():
        distance = haversine(lat, lng, workshop.latitude, workshop.longitude)
        workshop.distance = distance  # نضيفها ديناميكياً
        workshops_with_distance.append(workshop)

    # ترتيب الورش حسب المسافة
    sorted_workshops = sorted(workshops_with_distance, key=lambda w: w.distance)[:20]

    return render(request, 'services/nearby_workshops.html', {
        'workshops': sorted_workshops
    })


@login_required
def send_request(request, workshop_id):
    if request.method == 'POST':
        # حفظ طلب المساعدة
        workshop = Workshop.objects.get(id=workshop_id)
        Request.objects.create(
            driver=request.user,
            workshop=workshop,
            status='pending',
            latitude=request.POST['lat'],
            longitude=request.POST['lng']
        )
        return redirect('services:my_requests')
    return redirect('services:nearby_workshops')



def accept_request(request, request_id):
    if request.method == 'POST':
        help_request = Request.objects.get(id=request_id)
        help_request.status = 'accepted'
        help_request.save()

        messages.success(request, f"You accepted help request from {help_request.driver.username}")
        return redirect('services:incoming_requests')



