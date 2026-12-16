def get_density(vehicle_count):
    """Count के आधार पर density level"""
    if vehicle_count < 10:
        return "LOW"
    elif vehicle_count < 25:
        return "MEDIUM"
    else:
        return "HIGH"


def get_all_densities(counts):
    return {road: get_density(c) for road, c in counts.items()}