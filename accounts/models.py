from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings # Import settings

# الموسع لنموذج المستخدم الأساسي User Model
class User(AbstractUser):
    # حقول إضافية لتحديد نوع المستخدم
    is_driver = models.BooleanField(default=False)
    is_workshop = models.BooleanField(default=False)
    # حقل اختياري للموقع النصي (مثل المدينة) - سيتم ملؤه من ملف CSV
    location = models.CharField(max_length=255, blank=True, null=True) 
    # إضافة حقول خطوط الطول والعرض لتخزين موقع السائقين (والورش إذا لزم الأمر)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    # إضافة حقل الخدمة للسائقين
    service = models.CharField(max_length=255, blank=True, null=True)
    # إضافة حقل التقييم للسائقين
    rating = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.username

# --- Notification Model --- 
class Notification(models.Model):
    # User who receives the notification
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    # Notification message content
    message = models.TextField()
    # Timestamp when the notification was created
    timestamp = models.DateTimeField(auto_now_add=True)
    # Status indicating if the notification has been read
    is_read = models.BooleanField(default=False)
    # Optional link related to the notification (e.g., to a chat or request)
    link = models.URLField(max_length=200, blank=True, null=True)

    class Meta:
        ordering = ['-timestamp'] # Show newest notifications first

    def __str__(self):
        return f'Notification for {self.user.username}: {self.message[:30]}...'
# --- End Notification Model --- 

