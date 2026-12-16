import time
import threading


class TrafficSignalSimulator:
    """
    AI Traffic Signal Simulator:
    - हर cycle में सबसे ज्यादा traffic वाली road को पहले GREEN देता है
    - बाकी roads descending order में (ज्यादा vehicles पहले)
    - Timer countdown भी भेजता है
    """

    def __init__(self, roads, get_green_times_fn, on_update_fn, get_counts_fn=None):
        self.roads = roads
        self.get_green_times = get_green_times_fn
        self.on_update = on_update_fn
        self.get_counts = get_counts_fn

        self.active = False
        self.current_road = None
        self.current_state = "RED"
        self.remaining_time = 0
        self._thread = None

    def start(self):
        if self.active:
            return
        self.active = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self.active = False
        self.current_road = None
        self.current_state = "RED"
        self.remaining_time = 0
        self._notify_all_red()

    def get_status(self):
        status = {r: "RED" for r in self.roads}
        if self.current_road:
            status[self.current_road] = self.current_state
        return status

    def _get_priority_order(self):
        """Traffic counts के हिसाब से roads को sort करें (सबसे ज्यादा पहले)"""
        if self.get_counts is None:
            return list(self.roads)
        try:
            counts = self.get_counts()
        except:
            return list(self.roads)
        return sorted(self.roads, key=lambda r: counts.get(r, 0), reverse=True)

    def _run(self):
        while self.active:
            priority_roads = self._get_priority_order()
            counts = self.get_counts() if self.get_counts else {}

            print("=" * 50)
            print("🚦 New cycle — Priority order:")
            for r in priority_roads:
                c = counts.get(r, 0) if counts else "?"
                print(f"   {r.upper()}: {c} vehicles")
            print("=" * 50)

            for road in priority_roads:
                if not self.active:
                    return

                green_time = self.get_green_times().get(road, 15)

                # GREEN
                self.current_road = road
                self.current_state = "GREEN"
                self._countdown(green_time)
                if not self.active:
                    return

                # YELLOW
                self.current_state = "YELLOW"
                self._countdown(3)
                if not self.active:
                    return

        self._notify_all_red()

    def _countdown(self, seconds):
        for remaining in range(seconds, 0, -1):
            if not self.active:
                return
            self.remaining_time = remaining
            self._notify()
            time.sleep(1)

    def _notify(self):
        if self.on_update:
            self.on_update(
                self.get_status(),
                self.current_road,
                self.remaining_time,
                self.current_state,
            )

    def _notify_all_red(self):
        if self.on_update:
            self.on_update({r: "RED" for r in self.roads}, None, 0, "RED")