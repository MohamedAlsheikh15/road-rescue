from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import User
from services.models import Request
from chat.models import Message
from services.models import Workshop


def home(request):
    return render(request, 'accounts/home.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            return render(request, 'accounts/login.html', { 'error': 'بيانات خاطئة' })
    return render(request, 'accounts/login.html')



def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user_type = request.POST.get('user_type')

        # تحقق من أن اسم المستخدم غير مكرر
        if User.objects.filter(username=username).exists():
            messages.error(request, "This username is already taken. Please try another one.")
            return redirect('register')

        # إنشاء المستخدم
        user = User.objects.create_user(username=username, password=password)

        if user_type == 'driver':
            user.is_driver = True

        elif user_type == 'workshop':
            user.is_workshop = True
            user.save()

            # إنشاء ورشة مرتبطة بالمستخدم
            Workshop.objects.create(
                user=user,
                name=request.POST.get('workshop_name', 'Unnamed Workshop'),
                services=request.POST.get('workshop_services', 'General Services'),
                latitude = request.POST.get('latitude') or 30.0444 ,
                longitude = request.POST.get('longitude') or 31.2357 ,
                rating=0 
            )

        user.save()
        login(request, user)
        return redirect('dashboard')

    return render(request, 'accounts/register.html')




@login_required
def dashboard(request):
    # إشعارات الرسائل
    unread_count = Message.objects.filter(receiver=request.user, is_read=False).count()
    if unread_count > 0:
        messages.info(request, f"You have {unread_count} unread message(s).")

    # إشعار قبول الطلبات للسائق
    if request.user.is_driver:
        accepted_requests = Request.objects.filter(driver=request.user, status='accepted')
        if accepted_requests.exists():
            messages.info(request, "Your request was accepted! The workshop will contact you shortly.")
    
    return render(request, 'accounts/dashboard.html')


@login_required
def logout_view(request):
    logout(request)
    return redirect('home')

def about(request):
    return render(request, 'accounts/about.html')

