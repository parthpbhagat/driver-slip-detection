import cv2
import numpy as np
import pygame
import os

# ---------- Alarm setup ----------
alarm_available = False
try:
    pygame.mixer.init()
    if os.path.exists("beep-01a.wav"):
        pygame.mixer.music.load("beep-01a.wav")
        alarm_available = True
    else:
        print("Warning: beep-01a.wav not found — alarm disabled")
except Exception as e:
    print(f"Warning: pygame mixer init failed ({e}) — alarm disabled")

def play_alarm():
    if not alarm_available:
        return
    try:
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.play()
    except Exception:
        pass

# ---------- Cascade Classifier setup ----------
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)
eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_eye.xml'
)


LEFT_EYE_INDEX = [33, 160, 158, 133, 153, 144]
RIGHT_EYE_INDEX = [362, 385, 387, 263, 373, 380]

DROWSINESS_THRESHOLD = 25  # Increased threshold - need 25+ consecutive frames with no eyes
consecutive_no_eyes = 0
consecutive_eyes_open = 0

def detect_drowsiness(frame):
    """
    Detect drowsiness using Haar Cascade classifiers.
    Returns True if drowsy, False otherwise.
    """
    global consecutive_no_eyes, consecutive_eyes_open
    
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)
    
    drowsy_detected = False
    
    if len(faces) > 0:
        for (x, y, w, h) in faces:
            roi_gray = gray[y:y+h, x:x+w]
            
            # Detect eyes in face region with stricter parameters
            eyes = eye_cascade.detectMultiScale(roi_gray, 1.05, 8)
            
            # Draw face rectangle
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
            
            # If we detect 2 or more eyes clearly
            if len(eyes) >= 2:
                consecutive_no_eyes = 0
                consecutive_eyes_open += 1
                # Draw eye rectangles
                for (ex, ey, ew, eh) in eyes[:2]:
                    cv2.rectangle(roi_gray, (ex, ey), (ex+ew, ey+eh), (0, 255, 0), 2)
            else:
                # Reset eyes_open counter, increment no_eyes counter
                consecutive_eyes_open = 0
                consecutive_no_eyes += 1
                
                # Only trigger alarm if we've failed to detect eyes for many frames
                if consecutive_no_eyes >= DROWSINESS_THRESHOLD:
                    drowsy_detected = True
                    consecutive_no_eyes = max(0, consecutive_no_eyes - 5)  # Reduce counter slightly
    else:
        # No face detected - reset counters
        consecutive_no_eyes = 0
        consecutive_eyes_open = 0
    
    return drowsy_detected

# ---------- Camera ----------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: cannot open camera. Check camera connection or index.")
    cap.release()
    raise SystemExit(1)

print("Starting drowsiness detection... Press 'q' to quit.")

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    # Detect drowsiness
    if detect_drowsiness(frame):
        play_alarm()
        cv2.putText(frame, "DROWSY! - ALERT!", (50, 100),
                  cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
    
    cv2.imshow("Driver Drowsiness Detection", frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("Detection stopped.")



