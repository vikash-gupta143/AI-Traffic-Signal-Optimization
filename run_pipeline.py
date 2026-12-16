import os
import time
from src.counter import count_vehicles_in_video
from src.density import get_all_densities
from src.signal_ai import calculate_green_times

ROADS = ["north", "south", "east", "west"]
VIDEO_DIR = "data/videos"

print("=" * 60)
print("🚦 AI TRAFFIC SIGNAL OPTIMIZATION — FULL PIPELINE")
print("=" * 60)

# ---------- STEP 1: हर रोड पर vehicles count ----------
counts = {}
for road in ROADS:
    video_path = os.path.join(VIDEO_DIR, f"{road}.mp4")
    print(f"\n🔍 {road.upper()} road पर vehicles detect हो रहे हैं...")
    start = time.time()
    count = count_vehicles_in_video(video_path, sample_frames=15)
    elapsed = time.time() - start
    counts[road] = count
    print(f"   ✅ {road.upper()}: {count} vehicles  (⏱ {elapsed:.1f} sec)")

# ---------- STEP 2: Density calculate ----------
densities = get_all_densities(counts)

# ---------- STEP 3: AI Green time calculate ----------
green_times = calculate_green_times(counts)

# ---------- STEP 4: Final Report ----------
print("\n" + "=" * 60)
print("📊 FINAL TRAFFIC REPORT")
print("=" * 60)
print(f"{'Road':<8} {'Vehicles':<10} {'Density':<10} {'Green Time':<12}")
print("-" * 60)
for road in ROADS:
    print(f"{road.upper():<8} {counts[road]:<10} {densities[road]:<10} {green_times[road]} sec")
print("-" * 60)
print(f"{'TOTAL':<8} {sum(counts.values()):<10} {'':<10} {sum(green_times.values())} sec")
print("=" * 60)