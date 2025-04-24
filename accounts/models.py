from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    is_driver = models.BooleanField(default=False)
    is_workshop = models.BooleanField(default=False)
    phone = models.CharField(max_length=15)
    location = models.CharField(max_length=255, blank=True)
