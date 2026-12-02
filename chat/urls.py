from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.chat_list, name='chat_list'),
    path('chatbot/', views.chat_with_gemini, name='chat_with_gemini'),
    path('conversation/<int:user_id>/', views.chat_view, name='chat_view'),
    path('conversation/<int:user_id>/fetch/', views.fetch_messages, name='fetch_messages'),
    path('conversation/<int:user_id>/send/', views.send_message, name='send_message'),
]



