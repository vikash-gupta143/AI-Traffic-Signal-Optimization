from ultralytics import YOLO
import cv2

model = YOLO("yolov8n.pt")

VEHICLE_CLASSES = {2: "CAR", 3: "BIKE", 5: "BUS", 7: "TRUCK"}

# हर vehicle के लिए अलग रंग (B, G, R)
COLORS = {
    "CAR":   (0, 255, 0),      # हरा
    "BIKE":  (255, 255, 0),    # पीला
    "BUS":   (0, 165, 255),    # नारंगी
    "TRUCK": (255, 0, 0),      # नीला
}


def detect_vehicles(frame, resize_width=640):
    """
    Frame पर YOLO detection करता है और हर vehicle पर
    उसका नाम (CAR/BIKE/BUS/TRUCK) लिखता है।
    """
    h_orig, w_orig = frame.shape[:2]

    if w_orig > resize_width:
        scale = resize_width / w_orig
        small = cv2.resize(frame, (resize_width, int(h_orig * scale)))
    else:
        scale = 1.0
        small = frame

    results = model(small, verbose=False)[0]

    count = 0
    for box in results.boxes:
        cls_id = int(box.cls[0])
        if cls_id not in VEHICLE_CLASSES:
            continue

        count += 1
        label = VEHICLE_CLASSES[cls_id]
        color = COLORS[label]

        x1, y1, x2, y2 = map(int, box.xyxy[0])

        if scale != 1.0:
            x1 = int(x1 / scale)
            y1 = int(y1 / scale)
            x2 = int(x2 / scale)
            y2 = int(y2 / scale)

        # Box draw करें
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # Label (नाम) के लिए background
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.6
        thickness = 2
        (text_w, text_h), baseline = cv2.getTextSize(label, font, font_scale, thickness)

        # Text box के ऊपर दिखाएँ
        label_y = y1 - 10 if y1 - 10 > text_h else y1 + text_h + 10
        cv2.rectangle(frame,
                      (x1, label_y - text_h - 5),
                      (x1 + text_w + 10, label_y + baseline),
                      color, -1)   # filled background

        # Text सफेद रंग में
        cv2.putText(frame, label, (x1 + 5, label_y),
                    font, font_scale, (0, 0, 0), thickness)

    return frame, count