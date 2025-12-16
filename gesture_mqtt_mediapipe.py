import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.framework.formats import landmark_pb2  # FIX dessin landmarks
import paho.mqtt.client as mqtt
from datetime import datetime
import sqlite3
import os
from collections import Counter

# ==============================
# 1. SQLite Setup
# ==============================
DB_PATH = "gestures.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gestures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            gesture TEXT,
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()
    print("✅ Base SQLite prête !")

def save_gesture(gesture):
    if gesture is None or gesture == "No hand detected":
        return  # Ne sauvegarde pas "None"
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO gestures (gesture, timestamp) VALUES (?, ?)", (gesture, timestamp))
    conn.commit()
    conn.close()
    print(f"💾 Sauvegardé : {gesture} à {timestamp}")

init_db()

# ==============================
# 2. MQTT Setup
# ==============================
BROKER = "44bd337a494044099347cc0234bdde7c.s1.eu.hivemq.cloud"  # Ton nouveau broker
PORT = 8883
USERNAME = "hivemq.webclient.1765288213976"
PASSWORD = "vP2l:I8g;q7Ow!0,AKeB"
TOPIC = "gestures/detections"

mqtt_client = mqtt.Client(protocol=mqtt.MQTTv5)  # Évite warning dépréciation
mqtt_client.username_pw_set(USERNAME, PASSWORD)
mqtt_client.tls_set()

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ Connecté à HiveMQ Cloud !")
    else:
        print(f"❌ Erreur connexion MQTT (code {rc})")

mqtt_client.on_connect = on_connect
mqtt_client.connect(BROKER, PORT, 60)
mqtt_client.loop_start()
print("Tentative de connexion MQTT...")

# ==============================
# 3. MediaPipe
# ==============================
MODEL_PATH = "gesture_recognizer.task"

BaseOptions = python.BaseOptions
GestureRecognizer = vision.GestureRecognizer
GestureRecognizerOptions = vision.GestureRecognizerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

options = GestureRecognizerOptions(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=VisionRunningMode.IMAGE,
    num_hands=1
)

recognizer = GestureRecognizer.create_from_options(options)
print("✅ Modèle MediaPipe chargé !")

# Webcam
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("❌ Webcam non détectée")

# Buffer + dernier geste
gesture_buffer = []
BUFFER_SIZE = 5
last_published_gesture = None

# Style dessin
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_hands = mp.solutions.hands

print("✅ Démo lancée ! Fais des gestes (q pour quitter).")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

    results = recognizer.recognize(mp_image)

    current_gesture = "No hand detected"
    confidence = 0.0

    if results.gestures:
        top_gesture = results.gestures[0][0]
        gesture_name = top_gesture.category_name
        confidence = top_gesture.score

        if confidence > 0.6:
            gesture_buffer.append(gesture_name)
            if len(gesture_buffer) > BUFFER_SIZE:
                gesture_buffer.pop(0)
            if gesture_buffer:
                current_gesture = Counter(gesture_buffer).most_common(1)[0][0]

    # Publication + sauvegarde SEULEMENT si geste valide et changé
    if current_gesture != "No hand detected" and current_gesture != last_published_gesture:
        payload = f"{current_gesture} ({confidence:.2f})"
        info = mqtt_client.publish(TOPIC, payload)
        if info.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"📤 Publié sur MQTT : {payload}")
        save_gesture(current_gesture)
        last_published_gesture = current_gesture

    # Affichage
    cv2.putText(frame, f"Gesture: {current_gesture}", (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
    if current_gesture != "No hand detected":
        cv2.putText(frame, f"Conf: {confidence:.2f}", (10, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

    # Dessin landmarks FIXÉ (pas de crash)
    if results.hand_landmarks:
        for hand_landmarks in results.hand_landmarks:  # hand_landmarks est list[NormalizedLandmark]
            hand_landmark_list = landmark_pb2.NormalizedLandmarkList()
            hand_landmark_list.landmark.extend([
                landmark_pb2.NormalizedLandmark(x=lm.x, y=lm.y, z=lm.z) for lm in hand_landmarks
            ])
            mp_drawing.draw_landmarks(
                frame,
                hand_landmark_list,
                mp_hands.HAND_CONNECTIONS,
                mp_drawing_styles.get_default_hand_landmarks_style(),
                mp_drawing_styles.get_default_hand_connections_style()
            )

    cv2.imshow("Projet IoT Complet - Gesture + MQTT + SQLite", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cleanup
cap.release()
cv2.destroyAllWindows()
mqtt_client.loop_stop()
mqtt_client.disconnect()
recognizer.close()
print("✅ Démo terminée !")