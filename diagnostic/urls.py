from django.urls import path
from . import views

app_name = 'diagnostic'

urlpatterns = [
    path('upload/', views.upload_diagnostic, name='upload'),
    # النتيجة بعد التحليل (هتتظبط لاحقًا)
    path('result/<int:pk>/', views.upload_diagnostic, name='result'),
]
