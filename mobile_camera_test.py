import cv2
import sys

# ⚠️ यहाँ अपना ACTUAL URL डालें (जो mobile app में दिख रहा है)
MOBILE_STREAM_URL = "http://192.0.0.4:8080/video"

print(f"📱 Mobile stream से connect कर रहे हैं: {MOBILE_STREAM_URL}")
print("   (अगर 5 sec में नहीं खुला तो URL check करें)")

cap = cv2.VideoCapture(MOBILE_STREAM_URL)

if not cap.isOpened():
    print("❌ Mobile camera नहीं खुला!")
    print("   Check करें:")
    print("   1. Mobile IP Camera app चल रही है?")
    print("   2. URL सही है? (जैसे /video या /shot.jpg)")
    print("   3. Mobile और laptop एक ही Wi-Fi पर हैं?")
    sys.exit()

print("✅ Connected! Window खुल रही है (q = quit)")

while True:
    ret, frame = cap.read()
    if not ret:
        print("❌ Frame नहीं आ रहा — stream बंद हो गया")
        break

    cv2.imshow("Mobile Camera Live", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("✅ बंद")