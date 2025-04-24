from django.urls import path
from . import views

app_name = 'services'

urlpatterns = [
    path('nearby/', views.nearby_workshops, name='nearby_workshops'),
    path('send_request/<int:workshop_id>/', views.send_request, name='send_request'),
    path('my_requests/', views.my_requests, name='my_requests'),
    path('incoming_requests/', views.incoming_requests, name='incoming_requests'), 
     path('accept_request/<int:request_id>/', views.accept_request, name='accept_request'),
]

