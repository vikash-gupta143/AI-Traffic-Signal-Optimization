import os                      # ⬅️ यह line जोड़ी गई है (PORT के लिए ज़रूरी)
import time
import threading
import cv2
import torch
from flask import Flask, render_template, jsonify, request, Response
from ultralytics import YOLO

from src.density import get_all_densities
from src.signal_ai import calculate_green_times
from src.database import init_db, save_record, get_history
from src.simulator import TrafficSignalSimulator

app = Flask(__name__)
ROADS = ["north", "south", "east", "west"]

# ============================================================
# ⚠️ यहाँ अपने कैमरों के URL सेट करें
# ============================================================
CAMERA_URLS = {
    "north": "video",
    "south": "video",
    "east":  "video",
    "west":  "video"
}

# ============================================================
# ⚡ PERFORMANCE SETTINGS (Render CPU के लिए थोड़ा हल्का)
# ============================================================
JPEG_QUALITY = 50
DISPLAY_MAX_WIDTH = 480
STREAM_FPS_DELAY = 0.04
DETECTION_INTERVAL = 1.5

device = "cuda" if torch.cuda.is_available() else "cpu"

# ---------------- Global State ----------------
traffic_state = {
    "counts":          {r: 0 for r in ROADS},
    "densities":       {r: "LOW" for r in ROADS},
    "green_times":     {r: 15 for r in ROADS},
    "current_signal":  {r: "RED" for r in ROADS},
    "last_updated":    None,
    "running_signal":  None,
    "remaining_time":  0,
    "current_state":   "RED",
    "source":          {r: "video" for r in ROADS},
}

# ---------------- YOLO (GPU/CPU) ----------------
print("🔄 YOLO model load हो रहा है...")
print(f"🚀 Device: {device.upper()}")
if device == "cuda":
    print(f"🎮 GPU: {torch.cuda.get_device_name(0)}")

model = YOLO("yolov8n.pt")
if device == "cuda":
    model.to("cuda")
print("✅ YOLO ready")

VEHICLE_CLASSES = {2: "CAR", 3: "BIKE", 5: "BUS", 7: "TRUCK"}
COLORS = {
    "CAR":   (0, 255, 0),
    "BIKE":  (255, 255, 0),
    "BUS":   (0, 165, 255),
    "TRUCK": (255, 0, 0),
}
yolo_lock = threading.Lock()

def run_yolo(frame):
    try:
        h, w = frame.shape[:2]
        if w > 480:
            scale = 480 / w
            small = cv2.resize(frame, (480, int(h * scale)))
        else:
            scale = 1.0
            small = frame

        with yolo_lock:
            results = model(small, verbose=False, conf=0.3, device=device)[0]

        boxes = []
        for box in results.boxes:
            cls_id = int(box.cls[0])
            if cls_id in VEHICLE_CLASSES:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                if scale != 1.0:
                    x1 = int(x1 / scale); y1 = int(y1 / scale)
                    x2 = int(x2 / scale); y2 = int(y2 / scale)
                boxes.append((x1, y1, x2, y2, VEHICLE_CLASSES[cls_id]))

        return boxes, len(boxes)
    except Exception as e:
        print(f"⚠️ YOLO error: {e}")
        return [], 0

# ============================================================
# VIDEO SOURCE
# ============================================================
class VideoSource:
    def __init__(self, road, source_type, url=None):
        self.road = road
        self.source_type = source_type
        self.url = url
        self.cap = None
        self.latest_raw_frame = None
        self.last_boxes = []
        self.last_count = 0
        self.lock = threading.Lock()
        self.running = True
        self._open()

    def _open(self):
        if self.source_type == "mobile":
            self.cap = cv2.VideoCapture(self.url)
            try: self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            except: pass
        elif self.source_type == "webcam":
            self.cap = cv2.VideoCapture(0)
        else:
            self.cap = cv2.VideoCapture(f"data/videos/{self.road}.mp4")

        if not self.cap.isOpened():
            print(f"❌ {self.road.upper()} open नहीं हुआ ({self.source_type})")
            self.cap = None
        else:
            w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            print(f"✅ {self.road.upper()} ready ({self.source_type}) — {w}x{h}")

    def read_loop(self):
        while self.running:
            if self.cap is None:
                time.sleep(1); self._open(); continue

            ret, frame = self.cap.read()
            if not ret:
                if self.source_type == "video":
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0); continue
                else:
                    time.sleep(1); self._open(); continue

            with self.lock:
                self.latest_raw_frame = frame
            time.sleep(0.005)

    def get_display_frame(self):
        with self.lock:
            if self.latest_raw_frame is None: return None
            frame = self.latest_raw_frame.copy()
            boxes = list(self.last_boxes)
            count = self.last_count

        for (x1, y1, x2, y2, label) in boxes:
            color = COLORS[label]
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        cv2.putText(frame, f"{self.road.upper()} | {count}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        h, w = frame.shape[:2]
        if w > DISPLAY_MAX_WIDTH:
            scale = DISPLAY_MAX_WIDTH / w
            frame = cv2.resize(frame, (DISPLAY_MAX_WIDTH, int(h * scale)))
        return frame

    def set_detection(self, boxes, count):
        with self.lock:
            self.last_boxes = boxes
            self.last_count = count
        traffic_state["counts"][self.road] = count

    def stop(self):
        self.running = False
        if self.cap: self.cap.release()

video_sources = {}

# ============================================================
# DETECTION WORKER
# ============================================================
def detection_worker():
    print(f"🎯 Detection शुरू — हर {DETECTION_INTERVAL}s")
    while True:
        for road in ROADS:
            vs = video_sources.get(road)
            if vs is None: continue

            with vs.lock:
                if vs.latest_raw_frame is None: continue
                frame = vs.latest_raw_frame.copy()

            boxes, count = run_yolo(frame)
            vs.set_detection(boxes, count)
            time.sleep(DETECTION_INTERVAL)

def init_video_sources():
    global video_sources
    for vs in video_sources.values(): vs.stop()
    video_sources = {}

    for road in ROADS:
        url = CAMERA_URLS.get(road)
        if url and url != "video":
            vs = VideoSource(road, "mobile", url)
            traffic_state["source"][road] = "mobile"
        else:
            vs = VideoSource(road, "video")
            traffic_state["source"][road] = "video"

        video_sources[road] = vs
        threading.Thread(target=vs.read_loop, daemon=True).start()

    threading.Thread(target=detection_worker, daemon=True).start()

# ---------------- MJPEG ----------------
def generate_frames(road):
    while True:
        vs = video_sources.get(road)
        if vs is None: time.sleep(0.1); continue
        frame = vs.get_display_frame()
        if frame is None: time.sleep(0.1); continue

        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        time.sleep(STREAM_FPS_DELAY)

# ---------------- Simulator ----------------
def get_green_times(): return traffic_state["green_times"]
def get_counts(): return traffic_state["counts"]

def on_signal_update(status, current_road, remaining, state):
    traffic_state["current_signal"] = status
    traffic_state["running_signal"] = current_road
    traffic_state["remaining_time"] = remaining
    traffic_state["current_state"] = state

simulator = TrafficSignalSimulator(
    roads=ROADS, get_green_times_fn=get_green_times,
    on_update_fn=on_signal_update, get_counts_fn=get_counts,
)

# ---------------- Routes ----------------
@app.route("/")
def index(): return render_template("index.html")

@app.route("/video/<road>")
def video_feed(road):
    if road not in ROADS: return "Invalid road", 404
    return Response(generate_frames(road), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/api/state")
def get_state(): return jsonify(traffic_state)

@app.route("/api/recompute", methods=["POST"])
def recompute():
    counts = dict(traffic_state["counts"])
    densities = get_all_densities(counts)
    green_times = calculate_green_times(counts)
    
    traffic_state["densities"] = densities
    traffic_state["green_times"] = green_times
    traffic_state["last_updated"] = time.strftime("%H:%M:%S")

    save_record(counts, green_times)
    print(f"💾 Database: {counts}")
    return jsonify(traffic_state)

@app.route("/api/history")
def history(): return jsonify(get_history(20))

@app.route("/api/signal/start", methods=["POST"])
def start_signal(): simulator.start(); return jsonify({"status": "ok"})

@app.route("/api/signal/stop", methods=["POST"])
def stop_signal(): simulator.stop(); return jsonify({"status": "ok"})

# ============================================================
# INITIALIZATION — gunicorn-compatible (if __name__ के बाहर)
# ============================================================
init_db()
print("=" * 60)
print("🚦 AI Traffic Signal Optimization Server")
print(f"🚀 Device: {device.upper()}")
print("=" * 60)

init_video_sources()
print("✅ Video sources ready!")

try:
    from src.alerts import start_alert_monitor
    # start_alert_monitor(traffic_state, video_sources, get_last_frame_time)
except ImportError:
    print("⚠️ Alert monitor module not found, skipping...")

print("✅ Ready for gunicorn!")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port, use_reloader=False, threaded=True)