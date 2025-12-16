import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from collections import Counter
from mediapipe.framework.formats import landmark_pb2  # Pour dessin correct

# Chemin modèle
MODEL_PATH = "gesture_recognizer.task"

# Options minimales
BaseOptions = python.BaseOptions
GestureRecognizer = vision.GestureRecognizer
GestureRecognizerOptions = vision.GestureRecognizerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

options = GestureRecognizerOptions(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=VisionRunningMode.IMAGE,
    num_hands=1
)

try:
    recognizer = GestureRecognizer.create_from_options(options)
    print("✅ Modèle chargé avec succès !")
except Exception as e:
    print(f"❌ Erreur: {e}")
    exit()

# Webcam
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("❌ Webcam non détectée !")
    exit()

# Buffer stabilité
gesture_buffer = []
BUFFER_SIZE = 5

# Pour dessin landmarks (style officiel)
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_hands = mp.solutions.hands  # Juste pour les connexions

print("✅ Démo lancée ! Montre ta main (q pour quitter).")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)  # Miroir
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

    # Reconnaissance
    results = recognizer.recognize(mp_image)

    current_gesture = "No hand detected"
    confidence = 0.0

    if results.gestures:
        top_gesture = results.gestures[0][0]
        gesture_name = top_gesture.category_name
        confidence = top_gesture.score

        if confidence > 0.5:
            gesture_buffer.append(gesture_name)
            if len(gesture_buffer) > BUFFER_SIZE:
                gesture_buffer.pop(0)
            if gesture_buffer:
                current_gesture = Counter(gesture_buffer).most_common(1)[0][0]

    # Affichage geste
    cv2.putText(frame, f"Gesture: {current_gesture}", (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
    if current_gesture != "No hand detected":
        cv2.putText(frame, f"Conf: {confidence:.2f}", (10, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

    # Dessin landmarks CORRIGÉ (sans crash)
    if results.hand_landmarks:
        for hand_landmarks in results.hand_landmarks:
            # Convertir en NormalizedLandmarkList pour dessin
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

    cv2.imshow("MediaPipe Gesture Recognizer (Stable & Fixed)", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
recognizer.close()
print("✅ Démo terminée !")