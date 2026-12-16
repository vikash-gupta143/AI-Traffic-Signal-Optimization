import cv2
import time
from src.detector import detect_vehicles


def count_vehicles_in_video(video_path, sample_frames=15, verbose=False):
    """Video से average vehicle count निकालता है"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"❌ Video open नहीं हुई: {video_path}")
        return 0

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames == 0:
        cap.release()
        return 0

    step = max(1, total_frames // sample_frames)
    counts = []

    for i in range(0, total_frames, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ret, frame = cap.read()
        if not ret:
            break
        _, count = detect_vehicles(frame)
        counts.append(count)
        if verbose:
            print(f"   frame {i}: {count} vehicles")

    cap.release()
    if not counts:
        return 0
    avg = sum(counts) / len(counts)
    if verbose:
        print(f"   → {len(counts)} frames sampled, average = {avg:.1f}")
    return int(round(avg))


def count_vehicles_from_webcam(duration=8, cam_index=0):
    """Laptop webcam से live vehicle count"""
    cap = cv2.VideoCapture(cam_index)
    if not cap.isOpened():
        print(f"❌ Laptop Webcam (index={cam_index}) नहीं मिला")
        return 0

    print(f"📷 Laptop Webcam {duration} sec तक count कर रहा है...")
    counts = []
    start = time.time()
    frame_idx = 0

    while time.time() - start < duration:
        ret, frame = cap.read()
        if not ret:
            break
        frame_idx += 1
        if frame_idx % 3 == 0:
            _, c = detect_vehicles(frame)
            counts.append(c)
            cv2.putText(frame, f"Count: {c}", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            cv2.imshow("Laptop Webcam (q = quit)", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()
    if not counts:
        return 0
    avg = sum(counts) / len(counts)
    print(f"   → {len(counts)} samples, average = {avg:.1f}")
    return int(round(avg))


def count_vehicles_from_stream(stream_url, duration=8, verbose=True):
    """Mobile IP Camera stream से live vehicle count"""
    if verbose:
        print(f"📱 Mobile stream: {stream_url}")

    cap = cv2.VideoCapture(stream_url)
    if not cap.isOpened():
        print(f"❌ Stream खुल नहीं पाया: {stream_url}")
        print("   Check: mobile app चल रही? URL सही? Same Wi-Fi?")
        return 0

    counts = []
    start = time.time()
    frame_idx = 0

    while time.time() - start < duration:
        ret, frame = cap.read()
        if not ret:
            continue
        frame_idx += 1
        if frame_idx % 3 == 0:
            _, c = detect_vehicles(frame)
            counts.append(c)
            cv2.putText(frame, f"Live Count: {c}", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            cv2.imshow("Mobile Camera — Live Count (q = quit)", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()
    if not counts:
        print("⚠️ कोई frame नहीं मिला")
        return 0
    avg = sum(counts) / len(counts)
    if verbose:
        print(f"   → {len(counts)} samples, average = {avg:.1f}")
    return int(round(avg))