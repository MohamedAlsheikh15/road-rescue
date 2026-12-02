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
    driver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_requests") # User sending the request
    workshop = models.ForeignKey(Workshop, on_delete=models.SET_NULL, null=True, blank=True) # Optional: If request is for a workshop
    responder_driver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="received_requests") # Optional: If request is for a driver
    status = models.CharField(choices=[("pending", "Pending"), ("accepted", "Accepted"), ("rejected", "Rejected"), ("done", "Done")], max_length=20, default="pending")
    latitude = models.FloatField() # Location of the user needing help
    longitude = models.FloatField() # Location of the user needing help
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.workshop:
            return f"Request from {self.driver.username} to Workshop {self.workshop.name} ({self.status})"
        elif self.responder_driver:
            return f"Request from {self.driver.username} to Driver {self.responder_driver.username} ({self.status})"
        else:
            return f"Request from {self.driver.username} ({self.status}) - No responder assigned"


