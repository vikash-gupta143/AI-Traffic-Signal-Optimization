MIN_GREEN = 15
MAX_GREEN = 60
TOTAL_CYCLE = 120   # चारों roads का कुल green time (लगभग)


def calculate_green_times(vehicle_counts):
    """
    vehicle_counts = {'north': 30, 'south': 20, 'east': 10, 'west': 5}
    Returns: {'north': 60, 'south': 40, 'east': 25, 'west': 15}
    """
    total = sum(vehicle_counts.values())

    if total == 0:
        # कोई गाड़ी नहीं → सबको बराबर
        return {road: TOTAL_CYCLE // 4 for road in vehicle_counts}

    green_times = {}
    for road, count in vehicle_counts.items():
        proportion = count / total
        time = int(proportion * TOTAL_CYCLE)
        time = max(MIN_GREEN, min(MAX_GREEN, time))
        green_times[road] = time

    # Normalize करें ताकि कुल TOTAL_CYCLE के बराबर हो
    scale = TOTAL_CYCLE / sum(green_times.values())
    green_times = {r: int(t * scale) for r, t in green_times.items()}

    return green_times