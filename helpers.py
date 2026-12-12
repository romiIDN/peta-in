# ChatGPT was used to discuss overall implementation approaches and debugging.
# Cursor was used to fix some of the input validation code.
# Gemini was used to implement the conversion between UTM and WGS84.
# The final implementation was reviewed and adapted by the author.

from math import sin, cos, tan, radians, sqrt, degrees, copysign, floor, isfinite


def validate_number(input_val, min_val, max_val, field_name, options=None): # Initializing options dictionary as None to prevent shared dictionary
    if input_val is None or isinstance(input_val, bool): # Checking if input value is empty or boolean-like to prevent Python interprets it as valid integer. Supports String and numeric values.
        return f"Missing or invalid {field_name} value."
    
    value = str(input_val).strip() # Removing unneseccary whitespaces.
    
    if options is None:
        options = {} # Options dictionary intialization

    if value == "":
        return f"{field_name} is required."
    
    try:
        number = float(value)
    except ValueError:
        return f"{field_name} must be a valid number."

    if not isfinite(number):
        return f"{field_name} must be a finite number."
    if options.get("exclusive_max", False) and number >= max_val: # False will be the default fallback value of options.get() if the specified key doesn't exist in options dict.
        return f"{field_name} must be less than {max_val}."
    if options.get("integer", False) and not number.is_integer():
        return f"{field_name} must be an integer."
    if number < min_val or number > max_val:
        return f"{field_name} must be between {min_val} and {max_val}."

def validate_wgs_dd(lat, lon):
    errors = [
        validate_number(lat, -90, 90, "Latitude"),
        validate_number(lon, -180, 180, "Longitude")
    ]
    return [error for error in errors if error] # error will be listed if it exists and not a None

def validate_dms_axis(degrees, minutes, seconds, max_degrees, name):
    errors = [
        validate_number(degrees, -max_degrees, max_degrees, f"{name} degrees", {"integer": True}),
        validate_number(minutes, 0, 59, f"{name} minutes", {"integer": True}),
        validate_number(seconds, 0, 60, f"{name} seconds", {"exclusive_max": True})
    ]

    errors = [error for error in errors if error]

    if not errors:
        degrees = float(degrees)
        minutes = float(minutes)
        seconds = float(seconds)
        if abs(degrees) == max_degrees and (minutes != 0 or seconds != 0): # Max degrees must have 0 minutes and 0 seconds
            errors.append(f"{name} cannot have minutes and seconds at {max_degrees} degrees")
    return errors

def validate_wgs_dms(lat_degrees, lat_minutes, lat_seconds, lon_degrees, lon_minutes, lon_seconds):
    errors = validate_dms_axis(lat_degrees, lat_minutes, lat_seconds, 90, "Latitude") 
    errors.extend(validate_dms_axis(lon_degrees, lon_minutes, lon_seconds, 180, "Longitude")) # Extending list to prevent nested lists return value
    
    return [error for error in errors if error]

def validate_utm(x, y, zone, hemisphere):
    errors = [
        validate_number(x, 100000, 900000, "Easting(X)"),
        validate_number(y, 0, 10000000, "Northing(Y)"),
        validate_number(zone, 1, 60, "UTM Zone", {"integer": True})
    ]
    if hemisphere not in ("N", "S"):
        errors.append(f"{hemisphere} is not a valid hemisphere")
    return [error for error in errors if error]

def convert_dd_to_dms(dd):
    dd = float(dd) # Float preserves the negative sign of -0
    
    sign = copysign(1, dd) # Value with the magnitude of 1 and sign of dd
    dd = abs(dd)

    degrees = floor(dd)
    minutes = floor((dd - degrees) * 60)
    seconds = round(((dd - degrees) * 60 - minutes) * 60, 3)

    # Making sure that seconds and minutes doesn't go beyond 60 after seconds rounding
    if (seconds >= 60):
        seconds = 0
        minutes += 1

    if (minutes >= 60):
        minutes = 0
        degrees += 1
    
    degrees = int(degrees * sign)

    if sign < 0 and degrees == 0:
        degrees = "-0" # specify the return in String to preserve the minus
    else:
        degrees = str(degrees)

    return degrees, minutes, seconds


def convert_wgs_to_utm(lat, lon):
    lat = float(lat)
    lon = float(lon)

    if not (-80 <= lat <= 84):
        return None
    
    # Determine Zone and Meridian
    if lon == 180:
        zone = 60
    else:
        zone = int(((lon + 180) / 6) + 1)
    meridian = ((zone - 1) * 6) - 180 + 3

    # Convert Degrees to Radians
    lat_rad = radians(lat)
    lon_rad = radians(lon)
    meridian_rad = radians(meridian)

    # WGS84 Ellipsoid Constants
    a = 6378137.0  # semi-major axis (meters)
    f = 1 / 298.257223563  # flattening
    b = a * (1 - f)  # semi-minor axis (meters)

    e2 = (a**2 - b**2) / (a**2)
    e_prime2 = (a**2 - b**2) / (b**2)
    k0 = 0.9996

    # Calculate Intemediate Terms
    delta_lon = lon_rad - meridian_rad
    N = a / sqrt(1 - e2 * sin(lat_rad)**2)
    T = tan(lat_rad)**2
    C = e_prime2 * cos(lat_rad)**2
    A = cos(lat_rad) * delta_lon

    # Meridional Arc Length
    A0 = 1 - (e2 / 4) - (3 * e2**2 / 64) - (5 * e2**3 / 256) - (175 * e2**4 / 16384)
    A2 = (3 * e2 / 8) + (3 * e2**2 / 32) + (45 * e2**3 / 1024) + (105 * e2**4 / 4096)
    A4 = (15 * e2**2 / 256) + (45 * e2**3 / 1024) + (525 * e2**4 / 16384)
    A6 = (35 * e2**3 / 3072) + (175 * e2**4 / 12288)
    A8 = (315 * e2**4 / 131072)

    M = a * (
        A0 * lat_rad
        - A2 * sin(2 * lat_rad)
        + A4 * sin(4 * lat_rad)
        - A6 * sin(6 * lat_rad)
        + A8 * sin(8 * lat_rad)
    )

    # Easting and Northing
    easting = k0 * N * (A + (1 - T + C) * A**3 / 6 + (5 - 18 * T + T**2 + 72 * C - 58 * e_prime2) * A**5 / 120) + 500000.0
    northing = k0 * (M + N * tan(lat_rad) * (A**2 / 2 + (5 - T + 9 * C + 4 * C**2) * A**4 / 24 + (61 - 58 * T + T**2 + 600 * C - 330 * e_prime2) * A**6 / 720))

    if lat < 0:
        northing += 10000000.0
        hemisphere = 'S'
    else:
        hemisphere = 'N'

    return round(easting, 2), round(northing, 2), zone, hemisphere

def convert_dms_to_dd(degrees, minutes, seconds):
    degrees = float(degrees)
    minutes = float(minutes)
    seconds = float(seconds)

    sign = copysign(1, degrees)

    dd = abs(degrees) + (minutes / 60) + (seconds / 3600)

    return round(dd * sign, 6)

def convert_utm_to_wgs(easting, northing, zone, hemisphere):
    easting = float(easting)
    northing = float(northing)
    zone = int(zone)

    # Parameters validation
    if not 1 <= zone <= 60:
        raise ValueError("UTM zone mut be between 1 and 60")
    hemisphere = hemisphere.strip().upper()
    
    # WGS84 Ellipsoid Constants
    a = 6378137.0  # semi-major axis (meters)
    f = 1 / 298.257223563  # flattening
    b = a * (1 - f)  # semi-minor axis (meters)

    e2 = (a**2 - b**2) / (a**2)
    e_prime2 = (a**2 - b**2) / (b**2)
    k0 = 0.9996

    # Adjust Northing for Hemisphere
    if hemisphere == 'S':
        M = (northing - 10000000.0) / k0
    elif hemisphere == 'N':
        M = northing / k0
    else:
        raise ValueError("Invalid hemisphere")

    # Footprint Latitude (phi1)

    e_1 = (1 - sqrt(1 - e2)) / (1 + sqrt(1 - e2))
    mu = M / (a * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))

    phi1_rad = (mu
                + (3 * e_1 / 2 - 27 * e_1**3 / 32) * sin(2 * mu)
                + (21 * e_1**2 / 16 - 55 * e_1**4 / 32) * sin(4 * mu)
                + (151 * e_1**3 / 96) * sin(6 * mu)
                + (1097 * e_1**4 / 512) * sin(8 * mu))

    # Calculate Intermediate Terms
    x = easting - 500000.0
    N1 = a / sqrt(1.0 - e2 * sin(phi1_rad)**2)
    R1 = a * (1 - e2) / (1.0 - e2 * sin(phi1_rad)**2)**1.5
    T1 = tan(phi1_rad)**2
    C1 = e_prime2 * cos(phi1_rad)**2
    D = x / (N1 * k0)

    # Calculate Latitude & Longitude
    lat_rad = phi1_rad - (N1 * tan(phi1_rad) / R1) * (D**2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1**2 - 9 * e_prime2) * D**4 / 24 + (61 + 90 * T1 + 298 * C1 + 45 * T1**2 - 252 * e_prime2 - 3 * C1**2) * D**6 / 720)

    lon_origin_rad = radians((zone - 1) * 6 - 180 + 3)

    lon_rad = lon_origin_rad + (1 / cos(phi1_rad)) * (D - (1 + 2 * T1 + C1) * D**3 / 6 + (5 - 2 * C1 + 28 * T1 - 3 * C1**2 + 8 * e_prime2 + 24 * T1**2) * D**5 / 120)

    return round(degrees(lat_rad), 6), round(degrees(lon_rad), 6)