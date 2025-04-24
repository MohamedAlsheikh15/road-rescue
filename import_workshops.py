import csv
import os
import django

# إعداد بيئة Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")
django.setup()

from accounts.models import User
from services.models import Workshop

with open("workshops_with_users.csv", newline='', encoding='utf-8') as file:
    reader = csv.DictReader(file)
    count = 0
    for row in reader:
        # أنشئ أو احصل على المستخدم
        user, _ = User.objects.get_or_create(username=row["username"])
        
        # أنشئ الورشة
        Workshop.objects.create(
            user=user,
            name=row["name"],
            services=row["services"],
            latitude=row["latitude"],
            longitude=row["longitude"],
            rating=row["rating"],
        )
        count += 1

print(f"✅ Imported {count} workshops successfully.")
