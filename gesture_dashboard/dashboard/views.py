from django.shortcuts import render
from .models import Gesture
from django.http import HttpResponse
from datetime import datetime
import paho.mqtt.client as mqtt

# MQTT (même config)
BROKER = "44bd337a494044099347cc0234bdde7c.s1.eu.hivemq.cloud"
PORT = 8883
USERNAME = "hivemq.webclient.1765288213976"
PASSWORD = "vP2l:I8g;q7Ow!0,AKeB"
COMMAND_TOPIC = "device/commands"

client = mqtt.Client()
client.username_pw_set(USERNAME, PASSWORD)
client.tls_set()
client.connect(BROKER, PORT, 60)
client.loop_start()

def index(request):
    gestures = Gesture.objects.order_by('-id')[:20]
    total = Gesture.objects.count()
    last = gestures.first()

    # Statistiques par geste
    counts = {
        'Open_Palm': Gesture.objects.filter(gesture='Open_Palm').count(),
        'Closed_Fist': Gesture.objects.filter(gesture='Closed_Fist').count(),
        'Thumb_Up': Gesture.objects.filter(gesture='Thumb_Up').count(),
        'Thumb_Down': Gesture.objects.filter(gesture='Thumb_Down').count(),
        'Victory': Gesture.objects.filter(gesture='Victory').count(),
        'Pointing_Up': Gesture.objects.filter(gesture='Pointing_Up').count(),
        'ILoveYou': Gesture.objects.filter(gesture='ILoveYou').count(),
    }

    # Gestes aujourd'hui
    today = datetime.now().strftime("%Y-%m-%d")
    today_count = Gesture.objects.filter(timestamp__contains=today).count()

    context = {
        'gestures': gestures,
        'total_gestures': total,
        'last_gesture': last.gesture if last else "Aucun",
        'last_update': last.timestamp if last else "-",
        'today_count': today_count,
        'count_open_palm': counts['Open_Palm'],
        'count_closed_fist': counts['Closed_Fist'],
        'count_thumb_up': counts['Thumb_Up'],
        'count_thumb_down': counts['Thumb_Down'],
        'count_victory': counts['Victory'],
        'count_pointing_up': counts['Pointing_Up'],
        'count_iloveyou': counts['ILoveYou'],
    }
    return render(request, 'index.html', context)

def command(request, cmd):
    client.publish(COMMAND_TOPIC, cmd)
    return HttpResponse(f"Commande envoyée : {cmd}")