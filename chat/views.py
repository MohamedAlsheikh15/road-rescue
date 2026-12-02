from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse # Import reverse for generating URLs
from .models import Message
from accounts.models import User, Notification # Import Notification model
from services.models import Workshop, Request # Import Request model
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import google.generativeai as genai
from django.utils import timezone
from django.db.models import Q
from django.conf import settings
import json
from math import radians, cos, sin, asin, sqrt # Import math functions for haversine

# --- Haversine function to calculate distance --- 
def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance in kilometers between two points 
    on the earth (specified in decimal degrees)
    """
    if None in [lat1, lon1, lat2, lon2]:
        return float("inf") # Return infinity if location is missing
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles. Determines return value units.
    return c * r
# ---------------------------------------------

genai.configure(api_key=settings.GEMINI_API_KEY)

# --- Helper function to send requests to nearby drivers ---
def send_driver_requests(user, latitude, longitude):
    drivers_with_distance = []
    driver_users = User.objects.filter(
        is_driver=True, 
        latitude__isnull=False, 
        longitude__isnull=False
    ).exclude(id=user.id)

    for driver_user in driver_users:
        distance = haversine(latitude, longitude, driver_user.latitude, driver_user.longitude)
        drivers_with_distance.append({"user": driver_user, "distance": distance})
    
    sorted_drivers = sorted(drivers_with_distance, key=lambda d: d["distance"])[:5]

    if not sorted_drivers:
        return {"message": "I couldn\\\\'t find any drivers nearby right now. You could try asking for workshop assistance specifically, or check the \\\'Nearby Drivers/Workshops\\\' pages manually."}

    requests_sent_count = 0
    for driver_info in sorted_drivers:
        try:
            new_request = Request.objects.create(
                driver=user, 
                responder_driver=driver_info["user"], 
                status="pending",
                latitude=latitude,
                longitude=longitude
            )
            requests_sent_count += 1
            # Create notification for the responder driver
            Notification.objects.create(
                user=driver_info["user"],
                message=f"New help request received from {user.username}.",
                # link=reverse("services:request_detail", args=[new_request.id]) # Optional: Add link if detail view exists
            )
        except Exception as e:
            print(f"""Error creating request or notification for driver {driver_info['user'].id}: {e}""")

    # Generate the URL for the My Requests page
    my_requests_url = reverse("services:my_requests")
    confirmation_message = (
        f"Okay, I\\\\'ve automatically sent help requests to the {requests_sent_count} nearest drivers for you. "
        f"You can track their responses on your <a href='{my_requests_url}' target='_blank'>My Requests</a> page."
    )
    return {"message": confirmation_message}


# --- Helper function to send requests to nearby workshops ---
def send_workshop_requests(user, latitude, longitude):
    workshops_with_distance = []
    all_workshops = Workshop.objects.filter(
        latitude__isnull=False, 
        longitude__isnull=False
    ).select_related("user") 

    for workshop in all_workshops:
        distance = haversine(latitude, longitude, workshop.latitude, workshop.longitude)
        workshops_with_distance.append({"workshop": workshop, "distance": distance})
    
    sorted_workshops = sorted(workshops_with_distance, key=lambda w: w["distance"])[:5]

    if not sorted_workshops:
        return {"message": "I couldn\\\\'t find any workshops nearby with available location data. Would you like me to search for nearby drivers instead?"}

    requests_sent_count = 0
    for ws_info in sorted_workshops:
        try:
            new_request = Request.objects.create(
                driver=user, 
                workshop=ws_info["workshop"], 
                status="pending",
                latitude=latitude,
                longitude=longitude
            )
            requests_sent_count += 1
            # Create notification for the workshop user
            Notification.objects.create(
                user=ws_info["workshop"].user,
                message=f"New help request received from {user.username} for your workshop.",
                # link=reverse("services:request_detail", args=[new_request.id]) # Optional: Add link if detail view exists
            )
        except Exception as e:
            print(f"Error creating request or notification for workshop {ws_info['workshop'].id}: {e}")

    # Generate the URL for the My Requests page
    my_requests_url = reverse("services:my_requests")
    
    confirmation_message = (
        f"Okay, I've automatically sent help requests to the {requests_sent_count} nearest workshops for you. "
        f"You can track their responses on your <a href='{my_requests_url}' target='_blank'>My Requests</a> page."
    )
    return {"message": confirmation_message}


@csrf_exempt 
@login_required
def chat_with_gemini(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_message = data.get("message")
            action = data.get("action") # Check for button action
            request_type = data.get("type") # driver or workshop
            latitude = data.get("latitude")
            longitude = data.get("longitude")

            # --- Handle Button Actions --- 
            if action == "request_help" and request.user.is_driver:
                if latitude is None or longitude is None:
                    return JsonResponse({
                        "message": "I need your location to find nearby help. Please allow location access or wait for it to be acquired.",
                        "action_required": "get_location"
                    })
                
                if request_type == "driver":
                    result = send_driver_requests(request.user, latitude, longitude)
                    return JsonResponse(result)
                elif request_type == "workshop":
                    result = send_workshop_requests(request.user, latitude, longitude)
                    return JsonResponse(result)
                else:
                    return JsonResponse({"error": "Invalid help request type"}, status=400)
            
            # --- Handle Text Messages --- 
            elif user_message: 
                help_keywords = ["help", "assistance", "stuck", "breakdown", "broken", "need help", "مساعدة", "عطل", "مشكلة"]
                
                requesting_help = any(keyword in user_message.lower() for keyword in help_keywords)

                # --- If help keyword detected, show buttons --- 
                if requesting_help and request.user.is_driver:
                    return JsonResponse({
                        "message": "It looks like you need help. Please choose one of the options below:",
                        "action_required": "show_help_buttons" # Ask frontend to show buttons
                    })
                # --- End help keyword logic --- 
                
                # --- Default Gemini Interaction (if not help keyword or not driver) --- 
                else:
                    if not settings.GEMINI_API_KEY:
                         return JsonResponse({"message": "AI chat is currently unavailable (missing API key)."})
                    try:
                        model = genai.GenerativeModel(model_name='models/gemini-1.5-flash')
                        response = model.generate_content(user_message)
                        bot_message = response.text if hasattr(response, 'text') else "Sorry, I couldn't generate a response right now."
                        return JsonResponse({"message": bot_message})
                    except Exception as gemini_error:
                        print(f"Error calling Gemini API: {gemini_error}")
                        return JsonResponse({"message": "Sorry, there was an issue connecting to the AI assistant."})
                # --- End Default Gemini Interaction --- 

            else: # Neither button action nor text message
                return JsonResponse({"error": "Invalid request data"}, status=400)

        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)
        except User.DoesNotExist:
             return JsonResponse({"error": "User not found."}, status=404)
        except Workshop.DoesNotExist:
             return JsonResponse({"error": "Workshop not found."}, status=404)
        except Exception as e:
            print(f"Error in chat_with_gemini POST: {type(e).__name__} - {e}") 
            return JsonResponse({"error": "Sorry, I encountered an internal error processing your request."}, status=500)

    elif request.method == "GET":
        # Pass unread notifications count to the template context
        unread_notifications_count = 0
        if request.user.is_authenticated:
            unread_notifications_count = Notification.objects.filter(user=request.user, is_read=False).count()
        return render(request, 'chat/chatbot.html', {'unread_notifications_count': unread_notifications_count})
    else:
        return JsonResponse({"error": "Invalid request method"}, status=405)


# --- Other views (chat_view, fetch_messages, send_message, chat_list) --- 

@login_required
def chat_view(request, user_id):
    try:
        receiver = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return redirect("chat:chat_list") 
        
    messages = Message.objects.filter(
        Q(sender=request.user, receiver=receiver) | Q(sender=receiver, receiver=request.user)
    ).order_by("timestamp")

    # Mark messages from this sender as read
    Message.objects.filter(sender=receiver, receiver=request.user, is_read=False).update(is_read=True)
    # Mark related notifications as read (simple approach: mark all unread chat notifications)
    # A more specific approach might involve linking notifications to chats
    Notification.objects.filter(user=request.user, is_read=False, message__icontains=f"message from {receiver.username}").update(is_read=True)

    unread_notifications_count = Notification.objects.filter(user=request.user, is_read=False).count()

    return render(request, "chat/chat.html", {
        "receiver": receiver,
        "messages": messages,
        "unread_notifications_count": unread_notifications_count
    })

@login_required
def fetch_messages(request, user_id):
    try:
        receiver = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({"error": "Receiver not found"}, status=404)
        
    messages = Message.objects.filter(
         Q(sender=request.user, receiver=receiver) | Q(sender=receiver, receiver=request.user)
    ).order_by("timestamp")
    
    message_list = [
        {
            "sender": msg.sender.username,
            "content": msg.content,
            "time": timezone.localtime(msg.timestamp).strftime("%Y-%m-%d %H:%M")
        } for msg in messages
    ]
    return JsonResponse({"messages": message_list})

@csrf_exempt
@login_required
def send_message(request, user_id):
    if request.method == "POST":
        content = None
        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body)
                content = data.get("content")
            except json.JSONDecodeError:
                 return JsonResponse({"status": "fail", "error": "Invalid JSON data."}, status=400)
        else: 
            content = request.POST.get("content")
            
        if not content:
             return JsonResponse({"status": "fail", "error": "Message content cannot be empty."}, status=400)
        try:
            receiver = User.objects.get(id=user_id)
            msg = Message.objects.create(
                sender=request.user,
                receiver=receiver,
                content=content,
                timestamp=timezone.now()
            )
            # --- Create Notification for the receiver --- 
            try:
                chat_url = reverse("chat:chat_view", args=[request.user.id])
                Notification.objects.create(
                    user=receiver,
                    message=f"New message from {request.user.username}",
                    link=chat_url
                )
            except Exception as notify_error:
                 print(f"Error creating notification for message: {notify_error}")
            # --- End Notification Logic --- 
            return JsonResponse({"status": "ok"})
        except User.DoesNotExist:
             return JsonResponse({"status": "fail", "error": "Receiver not found."}, status=404)
        except Exception as e:
             print(f"Error sending message: {e}")
             return JsonResponse({"status": "fail", "error": "Could not send message."}, status=500)
    return JsonResponse({"status": "fail", "error": "Invalid request method."}, status=405)


@login_required
def chat_list(request):
    search_query = request.GET.get("search", "")
    users_query = User.objects.filter(Q(is_workshop=True) | Q(is_driver=True)).exclude(id=request.user.id)

    if search_query:
        workshop_ids_match = Workshop.objects.filter(name__icontains=search_query).values_list("user_id", flat=True)
        users_query = users_query.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(id__in=list(workshop_ids_match)) 
        ).distinct()

    workshop_names = {w.user_id: w.name for w in Workshop.objects.filter(user_id__in=users_query.filter(is_workshop=True).values_list('id', flat=True))}

    user_list = []
    for user in users_query:
        display_name = user.get_full_name() or user.username
        workshop_name = None
        if user.is_workshop:
            workshop_name = workshop_names.get(user.id)
            if workshop_name:
                display_name = workshop_name
                
        user_list.append({
            "id": user.id,
            "username": user.username,
            "display_name": display_name,
            "is_workshop": user.is_workshop,
            "is_driver": user.is_driver,
            "workshop_name": workshop_name
        })
        
    unread_notifications_count = Notification.objects.filter(user=request.user, is_read=False).count()

    return render(request, "chat/chat_list.html", {
        "users": user_list, 
        "search": search_query,
        "unread_notifications_count": unread_notifications_count
        })

# --- Notification Views (Add new views for notifications) --- 
@login_required
def notification_list(request):
    notifications = Notification.objects.filter(user=request.user)
    unread_count = notifications.filter(is_read=False).count()
    # Optionally mark all as read when viewing the list
    # notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'accounts/notification_list.html', {
        'notifications': notifications,
        'unread_notifications_count': unread_count
    })

@login_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    # Redirect to the notification link if it exists, otherwise back to list or previous page
    if notification.link:
        return redirect(notification.link)
    return redirect(request.META.get('HTTP_REFERER', 'accounts:notification_list')) # Redirect back

@login_required
def mark_all_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect('accounts:notification_list')

