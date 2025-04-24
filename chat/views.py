from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import Message
from accounts.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

@login_required
def chat_view(request, user_id):
    receiver = User.objects.get(id=user_id)
    messages = Message.objects.filter(
        sender__in=[request.user, receiver],
        receiver__in=[request.user, receiver]
    ).order_by('timestamp')


    messages.filter(receiver=request.user, is_read=False).update(is_read=True)

    return render(request, 'chat/chat.html', {
        'receiver': receiver,
        'messages': messages
    })

@login_required
def fetch_messages(request, user_id):
    receiver = User.objects.get(id=user_id)
    messages = Message.objects.filter(
        sender__in=[request.user, receiver],
        receiver__in=[request.user, receiver]
    ).order_by('timestamp')
    
    return JsonResponse({
        'messages': [
            {
                'sender': msg.sender.username,
                'content': msg.content,
                'time': msg.timestamp.strftime('%Y-%m-%d %H:%M')
            } for msg in messages
        ]
    })

@csrf_exempt
@login_required
def send_message(request, user_id):
    if request.method == 'POST':
        content = request.POST.get('content')
        receiver = User.objects.get(id=user_id)
        Message.objects.create(
            sender=request.user,
            receiver=receiver,
            content=content,
            timestamp=timezone.now()
        )
        return JsonResponse({'status': 'ok'})
    return JsonResponse({'status': 'fail'})





@login_required
def chat_list(request):
    if request.user.is_workshop:
        users = User.objects.filter(sent_messages__receiver=request.user).distinct()
    else:
        users = []
    return render(request, 'chat/chat_list.html', {'users': users})

