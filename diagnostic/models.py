from django.db import models
from accounts.models import User

class FaultCode(models.Model):
    code = models.CharField(max_length=10)
    description = models.TextField()
    severity = models.CharField(max_length=50)

class DiagnosticRequest(models.Model):
    image = models.ImageField(upload_to='diagnostics/')
    result = models.ForeignKey(FaultCode, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)