import cv2
from src.detector import detect_vehicles

print("📷 Webcam खोल रहे हैं... (बंद करने के लिए 'q' दबाएँ)")

cap = cv2.VideoCapture(0)   # 0 = default webcam

if not cap.isOpened():
    print("❌ Webcam नहीं मिला! क्या कोई और app (Zoom, Teams) इसे use कर रहा है?")
    exit()

frame_count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Frame नहीं मिला")
        break

    frame_count += 1

    # हर 3rd frame पर detection (तेज़ी के लिए)
    if frame_count % 3 == 0:
        frame, count = detect_vehicles(frame)
        cv2.putText(frame, f"Vehicles: {count}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

    cv2.imshow("Live Webcam Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("✅ Webcam बंद")