LEVELS = ["Low", "Moderate", "High", "Severe", "No Travel"]
LEVEL_SCORE = {name: i for i, name in enumerate(LEVELS)}


def _band(value, bounds):
    # bounds are the lower edges of Moderate, High, Severe, No Travel
    for i, edge in enumerate(bounds):
        if value < edge:
            return LEVELS[i]
    return LEVELS[-1]


def wind_level(mph):
    return _band(mph, [25, 35, 45, 55])


def rain_level(inches_per_hr):
    # Low <0.10, Moderate 0.10-0.25, High 0.25-0.50, Severe 0.50-1.00, No Travel >1.00
    if inches_per_hr <= 0.10:
        return "Low"
    if inches_per_hr <= 0.25:
        return "Moderate"
    if inches_per_hr <= 0.50:
        return "High"
    if inches_per_hr <= 1.00:
        return "Severe"
    return "No Travel"


def snow_level(inches_per_hr):
    # Low <0.5, Moderate 0.5-1.0, High 1.0-2.0, Severe 2.0-3.0, No Travel >3.0
    if inches_per_hr < 0.5:
        return "Low"
    if inches_per_hr <= 1.0:
        return "Moderate"
    if inches_per_hr <= 2.0:
        return "High"
    if inches_per_hr <= 3.0:
        return "Severe"
    return "No Travel"


def classify(wind_mph, rain_in, snow_in, load_lb):
    levels = {
        "wind": wind_level(wind_mph),
        "rain": rain_level(rain_in),
        "snow": snow_level(snow_in),
    }
    worst = max(levels.values(), key=lambda name: LEVEL_SCORE[name])

    # Load-based overrides driven by wind speed.
    if wind_mph >= 55:
        worst = "No Travel"
    elif 45 <= wind_mph <= 54 and load_lb > 30000:
        worst = "No Travel"
    elif 35 <= wind_mph <= 44 and load_lb > 40000:
        worst = _max_level(worst, "Severe")

    return worst, levels


def _max_level(a, b):
    return a if LEVEL_SCORE[a] >= LEVEL_SCORE[b] else b


def score(level):
    return LEVEL_SCORE[level]
