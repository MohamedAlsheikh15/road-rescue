from django.db import models
from accounts.models import User

class Workshop(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    services = models.TextField()
    latitude = models.FloatField()
    longitude = models.FloatField()
    rating = models.FloatField()




class Request(models.Model):
    driver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="requests")
    workshop = models.ForeignKey(Workshop, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(choices=[('pending', 'Pending'), ('accepted', 'Accepted'), ('done', 'Done')], max_length=20)
    latitude = models.FloatField()
    longitude = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)








