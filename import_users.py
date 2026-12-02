import csv
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")
django.setup()

from accounts.models import User, WorkshopProfile, DriverProfile

with open('workshops_and_drivers_egypt.csv', newline='', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)

    for row in reader:
        username = row.get('username')
        password = row.get('password') or 'Rescue123'  # لو مفيش باسورد هنستخدم الافتراضي
        is_driver = row.get('is_driver', '').lower() == 'true'
        is_workshop = row.get('is_workshop', '').lower() == 'true'
        location = row.get('location')
        name = row.get('name', '')

        # تأكد إن البيانات الأساسية موجودة
        if not username or not location:
            print(f"Skipping row with missing data: {row}")
            continue

        # تأكد إن اسم المستخدم مش مكرر
        if User.objects.filter(username=username).exists():
            print(f"User {username} already exists. Skipping...")
            continue

        try:
            # إنشاء المستخدم
            user = User.objects.create_user(
                username=username,
                password=password,
                is_driver=is_driver,
                is_workshop=is_workshop,
                location=location,
            )

            # إنشاء البروفايل المناسب
            if user.is_workshop:
                WorkshopProfile.objects.create(
                    user=user,
                    workshop_name=name,
                    phone_number='01000000000',
                    location=location
                )
                print(f"✅ Created workshop: {username}")
            elif user.is_driver:
                DriverProfile.objects.create(
                    user=user,
                    phone_number='01000000000',
                    car_model='Toyota Corolla'
                )
                print(f"✅ Created driver: {username}")

        except Exception as e:
            print(f"❌ Error creating user {username}: {e}")
