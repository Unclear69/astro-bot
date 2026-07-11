"""
VEDIC BIRTH CHART CALCULATOR - INTERACTIVE VERSION v3.0
========================================================

FEATURES:
    1. Asks for birth details step by step (no defaults)
    2. Automatically detects timezone from location (no timezone prompt)
    3. Converts location name to coordinates automatically
    4. Full chart calculation using Swiss Ephemeris (Lahiri ayanamsa)
    5. Interactive menu: choose which section to view, or view all
    6. Plain-English interpretation (no planet/house jargon)
    7. Self-contained with dependency checking

INSTALL (one-time):
    pip install pyswisseph geopy timezonefinder pytz

USAGE:
    python astrologer.py
"""

import sys
import subprocess
import importlib.util

# =======================================================================
# DEPENDENCY CHECKER - Auto-installs missing packages
# =======================================================================

def check_and_install(package_name, import_name=None):
    """Check if a package is installed, if not, install it."""
    if import_name is None:
        import_name = package_name
    
    # Check if package is installed
    if importlib.util.find_spec(import_name) is None:
        print(f"⚠️ Package '{package_name}' not found. Installing...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package_name])
            print(f"✓ '{package_name}' installed successfully.")
            return True
        except subprocess.CalledProcessError:
            print(f"❌ Failed to install '{package_name}'. Please install manually: pip install {package_name}")
            return False
    return True

# Check all required packages
print("\n" + "="*60)
print("CHECKING DEPENDENCIES...")
print("="*60)

packages = [
    ("swisseph", "swisseph"),
    ("geopy", "geopy"),
    ("timezonefinder", "timezonefinder"),
    ("pytz", "pytz")
]

all_installed = True
for pkg, imp in packages:
    if not check_and_install(pkg, imp):
        all_installed = False

if not all_installed:
    print("\n❌ Some packages failed to install. Please install them manually:")
    print("    pip install pyswisseph geopy timezonefinder pytz")
    sys.exit(1)

print("✓ All dependencies are installed.\n")

# Now import everything
import swisseph as swe
import datetime
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable
from timezonefinder import TimezoneFinder
import pytz

# =======================================================================
# SECTION 1: COLLECT BIRTH DATA (No defaults, no timezone prompt)
# =======================================================================

print("\n" + "="*60)
print("VEDIC BIRTH CHART CALCULATOR")
print("="*60)
print("\nEnter birth details below.")

# Date
print("\n--- DATE ---")
while True:
    try:
        year = int(input("Year (e.g., 1999): ").strip())
        month = int(input("Month (1-12): ").strip())
        day = int(input("Day (1-31): ").strip())
        datetime.datetime(year, month, day)
        break
    except ValueError:
        print("Invalid date. Please try again.")

# Time (local)
print("\n--- TIME (Local time at your birth location) ---")
while True:
    try:
        hour = int(input("Hour (0-23): ").strip())
        minute = int(input("Minute (0-59): ").strip())
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            break
        else:
            print("Invalid time. Hour 0-23, Minute 0-59.")
    except ValueError:
        print("Invalid input. Please enter numbers.")

# Location
print("\n--- LOCATION ---")
print("Enter your birth city and country (e.g., Stockholm, Sweden)")
print("Or enter latitude,longitude directly.")

lat = None
lon = None

while True:
    location_input = input("Location: ").strip()
    if not location_input:
        print("You must enter a location.")
        continue
    
    # Check for direct coordinates
    try:
        parts = location_input.split(',')
        if len(parts) == 2:
            lat = float(parts[0].strip())
            lon = float(parts[1].strip())
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                print(f"✓ Using coordinates: {lat}, {lon}")
                break
            else:
                print("Invalid coordinates. Latitude must be -90 to 90, longitude -180 to 180.")
                continue
    except ValueError:
        pass
    
    # Geocode
    print(f"Looking up '{location_input}'...")
    try:
        geolocator = Nominatim(user_agent="vedic_astrology_app")
        location = geolocator.geocode(location_input, timeout=10)
        if location:
            lat = location.latitude
            lon = location.longitude
            print(f"✓ Found: {location.address}")
            print(f"  Latitude: {lat:.4f}°N, Longitude: {lon:.4f}°E")
            break
        else:
            print("❌ Location not found. Try a different spelling, or enter coordinates directly.")
    except (GeocoderTimedOut, GeocoderUnavailable):
        print("⚠️ Geocoding service temporarily unavailable. Enter coordinates directly:")
        while True:
            try:
                coord_input = input("Latitude,Longitude: ").strip()
                parts = coord_input.split(',')
                if len(parts) == 2:
                    lat = float(parts[0].strip())
                    lon = float(parts[1].strip())
                    if -90 <= lat <= 90 and -180 <= lon <= 180:
                        print(f"✓ Using coordinates: {lat}, {lon}")
                        break
                    else:
                        print("Invalid coordinates.")
                else:
                    print("Enter as: latitude,longitude")
            except ValueError:
                print("Invalid input. Enter numbers.")
        break

# =======================================================================
# SECTION 2: DETECT TIMEZONE FROM LOCATION (AUTOMATIC)
# =======================================================================

print("\n--- TIMEZONE DETECTION ---")
print("Detecting timezone from location...")

try:
    tf = TimezoneFinder()
    timezone_str = tf.timezone_at(lat=lat, lng=lon)
    
    if timezone_str:
        tz = pytz.timezone(timezone_str)
        # Create local datetime
        local_dt = datetime.datetime(year, month, day, hour, minute)
        # Get UTC offset
        utc_offset = tz.utcoffset(local_dt)
        utc_offset_hours = utc_offset.total_seconds() / 3600
        print(f"✓ Timezone detected: {timezone_str} (UTC{utc_offset_hours:+.1f})")
    else:
        # Fallback: ask user
        print("⚠️ Could not detect timezone automatically.")
        print("Common offsets:")
        print("  India: +5.5")
        print("  US Eastern: -5.0 (or -4.0 during DST)")
        print("  UK: +0.0 (or +1.0 during BST)")
        print("  Australia Eastern: +10.0 (or +11.0 during DST)")
        utc_offset_hours = float(input("Enter UTC offset (e.g., 5.5 for IST): ").strip())
        
except Exception as e:
    print(f"⚠️ Error detecting timezone: {e}")
    print("Enter UTC offset manually:")
    print("  India: +5.5")
    print("  US Eastern: -5.0 (or -4.0 during DST)")
    print("  UK: +0.0 (or +1.0 during BST)")
    utc_offset_hours = float(input("UTC offset (e.g., 5.5 for IST): ").strip())

# Convert local time to UTC
utc_hour = hour + minute/60.0 - utc_offset_hours

print("\n" + "="*60)
print("BIRTH DATA CONFIRMED:")
print(f"  Date: {month}/{day}/{year}")
print(f"  Local Time: {hour}:{minute:02d}")
print(f"  UTC Time: {utc_hour:.2f} (UTC{utc_offset_hours:+.1f})")
print(f"  Location: {lat:.4f}°N, {lon:.4f}°E")
print("="*60)

# =======================================================================
# SECTION 3: CALCULATE CHART
# =======================================================================

# Constants
SIGNS = ["Aries","Taurus","Gemini","Cancer","Leo","Virgo",
         "Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces"]

NAKSHATRAS = [
    ("Ashwini", 0, "Ketu"), ("Bharani", 13.3333, "Venus"), ("Krittika", 26.6667, "Sun"),
    ("Rohini", 40.0000, "Moon"), ("Mrigashira", 53.3333, "Mars"), ("Ardra", 66.6667, "Rahu"),
    ("Punarvasu", 80.0000, "Jupiter"), ("Pushya", 93.3333, "Saturn"), ("Ashlesha", 106.6667, "Mercury"),
    ("Magha", 120.0000, "Ketu"), ("Purva Phalguni", 133.3333, "Venus"), ("Uttara Phalguni", 146.6667, "Sun"),
    ("Hasta", 160.0000, "Moon"), ("Chitra", 173.3333, "Mars"), ("Swati", 186.6667, "Rahu"),
    ("Vishakha", 200.0000, "Jupiter"), ("Anuradha", 213.3333, "Saturn"), ("Jyeshtha", 226.6667, "Mercury"),
    ("Mula", 240.0000, "Ketu"), ("Purva Ashadha", 253.3333, "Venus"), ("Uttara Ashadha", 266.6667, "Sun"),
    ("Shravana", 280.0000, "Moon"), ("Dhanishta", 293.3333, "Mars"), ("Shatabhisha", 306.6667, "Rahu"),
    ("Purva Bhadrapada", 320.0000, "Jupiter"), ("Uttara Bhadrapada", 333.3333, "Saturn"), ("Revati", 346.6667, "Mercury")
]

DASHA_PERIODS = {
    "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18, "Jupiter": 16,
    "Saturn": 19, "Mercury": 17, "Ketu": 7, "Venus": 20
}

PLANET_NAMES = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu"]

SIGN_RULERS = {
    "Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury",
    "Cancer": "Moon", "Leo": "Sun", "Virgo": "Mercury",
    "Libra": "Venus", "Scorpio": "Mars", "Sagittarius": "Jupiter",
    "Capricorn": "Saturn", "Aquarius": "Saturn", "Pisces": "Jupiter"
}

# Convert to UTC
jd_ut = swe.julday(year, month, day, utc_hour)

# Set sidereal mode
swe.set_sid_mode(swe.SIDM_LAHIRI)
ayanamsa = swe.get_ayanamsa_ut(jd_ut)

def sidereal(tropical_lon):
    sid = (tropical_lon - ayanamsa) % 360
    sign_idx = int(sid // 30)
    deg_in_sign = sid % 30
    return sid, SIGNS[sign_idx], deg_in_sign, sign_idx

# Ascendant
houses, ascmc = swe.houses(jd_ut, lat, lon, b'W')
asc_trop = ascmc[0]
asc_sid, asc_sign, asc_deg, asc_idx = sidereal(asc_trop)

# Planets
planet_ids = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY,
    "Venus": swe.VENUS, "Mars": swe.MARS, "Jupiter": swe.JUPITER,
    "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE,
}

planet_data = {}
for name, pid in planet_ids.items():
    xx, _ = swe.calc_ut(jd_ut, pid)
    sid, sign, deg, sign_idx = sidereal(xx[0])
    retro = xx[3] < 0
    house_num = (sign_idx - asc_idx) % 12 + 1
    planet_data[name] = {
        "degree": deg,
        "sign": sign,
        "sign_idx": sign_idx,
        "house": house_num,
        "retrograde": retro,
        "sidereal_lon": sid
    }

# Ketu (Rahu + 180)
rahu_sid = planet_data["Rahu"]["sidereal_lon"]
ketu_sid = (rahu_sid + 180) % 360
ketu_idx = int(ketu_sid // 30)
ketu_sign = SIGNS[ketu_idx]
ketu_deg = ketu_sid % 30
ketu_house = (ketu_idx - asc_idx) % 12 + 1
planet_data["Ketu"] = {
    "degree": ketu_deg,
    "sign": ketu_sign,
    "sign_idx": ketu_idx,
    "house": ketu_house,
    "retrograde": False,
    "sidereal_lon": ketu_sid
}

# House lords
def get_house_lord(house_num):
    sign_idx = (asc_idx + house_num - 1) % 12
    sign = SIGNS[sign_idx]
    return SIGN_RULERS[sign]

house_lords = {}
for h in range(1, 13):
    house_lords[h] = get_house_lord(h)

# Nakshatra (Moon's position)
def get_nakshatra(moon_sid_lon):
    for i, (name, start, lord) in enumerate(NAKSHATRAS):
        if moon_sid_lon >= start and moon_sid_lon < start + 13.3333:
            offset = moon_sid_lon - start
            pada = int(offset // 3.3333) + 1
            return name, lord, pada, i
    return NAKSHATRAS[-1][0], NAKSHATRAS[-1][2], 4, 26

moon_data = planet_data["Moon"]
moon_sid = moon_data["sidereal_lon"]
nakshatra, nakshatra_lord, pada, nakshatra_idx = get_nakshatra(moon_sid)

# Vimshottari Dasha
def get_dasha_at_birth():
    balance_years = DASHA_PERIODS[nakshatra_lord] * ((13.3333 - (moon_sid % 13.3333)) / 13.3333)
    return nakshatra_lord, balance_years

start_lord, start_balance = get_dasha_at_birth()

DASHA_CYCLE = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]

def build_dasha_timeline():
    """Builds the sequence of Mahadasha periods from birth onward, with real calendar dates."""
    birth_dt = datetime.datetime(year, month, day)
    timeline = []
    start_idx = DASHA_CYCLE.index(start_lord)
    cursor = birth_dt
    for i in range(12):  # covers well over 100 years from birth
        lord = DASHA_CYCLE[(start_idx + i) % 9]
        length_days = (start_balance * 365.25) if i == 0 else (DASHA_PERIODS[lord] * 365.25)
        end = cursor + datetime.timedelta(days=length_days)
        timeline.append({"lord": lord, "start": cursor, "end": end})
        cursor = end
    return timeline

dasha_timeline = build_dasha_timeline()

def get_current_dasha(target_date):
    maha_entry = next((e for e in dasha_timeline if e["start"] <= target_date < e["end"]), dasha_timeline[-1])
    current_maha = maha_entry["lord"]
    maha_start, maha_end = maha_entry["start"], maha_entry["end"]
    maha_remaining_years = (maha_end - target_date).days / 365.25
    maha_elapsed_years = (target_date - maha_start).days / 365.25

    # Antardashas (sub-periods) within this Mahadasha
    antar_cursor = maha_start
    maha_full_years = DASHA_PERIODS[current_maha]
    maha_idx = DASHA_CYCLE.index(current_maha)
    current_antar, antar_start, antar_end = current_maha, maha_start, maha_end
    for i in range(9):
        sub_lord = DASHA_CYCLE[(maha_idx + i) % 9]
        sub_length_days = DASHA_PERIODS[sub_lord] * 365.25 * (maha_full_years / 120)
        sub_end = antar_cursor + datetime.timedelta(days=sub_length_days)
        if antar_cursor <= target_date < sub_end:
            current_antar, antar_start, antar_end = sub_lord, antar_cursor, sub_end
            break
        antar_cursor = sub_end

    antar_remaining_years = (antar_end - target_date).days / 365.25
    antar_elapsed_years = (target_date - antar_start).days / 365.25

    return {
        "maha": current_maha, "maha_start": maha_start, "maha_end": maha_end,
        "maha_elapsed_years": maha_elapsed_years, "maha_remaining_years": maha_remaining_years,
        "antar": current_antar, "antar_start": antar_start, "antar_end": antar_end,
        "antar_elapsed_years": antar_elapsed_years, "antar_remaining_years": antar_remaining_years,
    }

current_date = datetime.datetime.now()
dasha_now = get_current_dasha(current_date)
current_maha = dasha_now["maha"]
current_antar = dasha_now["antar"]
maha_remaining_years = dasha_now["maha_remaining_years"]

# Which Mahadashas ahead are classically viewed as tougher/karmic (Saturn, Rahu, Ketu, Mars),
# plus whichever planet rules the 8th house (sudden change/hidden trouble) for this specific chart.
CHALLENGING_DASHA_LORDS = {"Saturn", "Rahu", "Ketu", "Mars"}
eighth_lord = house_lords[8]

# Transits (current planet positions)
def get_current_positions():
    now = datetime.datetime.now()
    jd_now = swe.julday(now.year, now.month, now.day, 0)
    current_data = {}
    for name, pid in planet_ids.items():
        xx, _ = swe.calc_ut(jd_now, pid)
        sid, sign, deg, sign_idx = sidereal(xx[0])
        current_data[name] = {
            "degree": deg,
            "sign": sign,
            "sign_idx": sign_idx,
            "sidereal_lon": sid
        }
    rahu_sid_now = current_data["Rahu"]["sidereal_lon"]
    ketu_sid_now = (rahu_sid_now + 180) % 360
    ketu_idx_now = int(ketu_sid_now // 30)
    current_data["Ketu"] = {
        "degree": ketu_sid_now % 30,
        "sign": SIGNS[ketu_idx_now],
        "sign_idx": ketu_idx_now,
        "sidereal_lon": ketu_sid_now
    }
    return current_data

current_positions = get_current_positions()

# Aspects
def get_aspecting_planets(planet_name, planet_data_dict):
    aspects = []
    for name, pdata in planet_data_dict.items():
        if name == planet_name:
            continue
        aspect_houses = []
        if name in ["Sun", "Moon", "Mercury", "Venus"]:
            aspect_houses = [7]
        elif name == "Mars":
            aspect_houses = [4, 7, 8]
        elif name in ["Jupiter", "Rahu", "Ketu"]:
            aspect_houses = [5, 7, 9]
        elif name == "Saturn":
            aspect_houses = [3, 7, 10]
        
        for h in aspect_houses:
            target_house = (pdata["sign_idx"] + h - 1) % 12 + 1
            if target_house == planet_data_dict[planet_name]["house"]:
                aspects.append(name)
                break
    return aspects

aspect_map = {}
for name in planet_data.keys():
    aspect_map[name] = get_aspecting_planets(name, planet_data)

# =======================================================================
# SECTION 3B: ADVANCED TECHNIQUES (dignity, yogas, doshas, karakas, nakshatra lore)
# =======================================================================

OWN_SIGNS = {
    "Sun": ["Leo"], "Moon": ["Cancer"], "Mars": ["Aries", "Scorpio"],
    "Mercury": ["Gemini", "Virgo"], "Jupiter": ["Sagittarius", "Pisces"],
    "Venus": ["Taurus", "Libra"], "Saturn": ["Capricorn", "Aquarius"]
}
EXALTATION = {  # (sign, exact degree of deepest exaltation)
    "Sun": ("Aries", 10), "Moon": ("Taurus", 3), "Mars": ("Capricorn", 28),
    "Mercury": ("Virgo", 15), "Jupiter": ("Cancer", 5),
    "Venus": ("Pisces", 27), "Saturn": ("Libra", 20)
}
DEBILITATION = {
    "Sun": "Libra", "Moon": "Scorpio", "Mars": "Cancer", "Mercury": "Pisces",
    "Jupiter": "Capricorn", "Venus": "Virgo", "Saturn": "Aries"
}
COMBUSTION_ORB = {"Moon": 12, "Mars": 17, "Mercury": 12, "Jupiter": 11, "Venus": 10, "Saturn": 15}
CLASSICAL_7 = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

NAKSHATRA_INFO = {
    "Ashwini": ("Ashwini Kumaras", "Horse's head", "fast-acting, pioneering, natural healing instinct"),
    "Bharani": ("Yama", "Yoni", "intense, disciplined, transformative under pressure"),
    "Krittika": ("Agni", "Razor/flame", "sharp, purifying, cuts through illusion"),
    "Rohini": ("Brahma", "Ox-cart", "sensual, creative, growth and abundance-oriented"),
    "Mrigashira": ("Soma", "Deer's head", "gentle searcher, restless curiosity"),
    "Ardra": ("Rudra", "Teardrop", "transformation through emotional storms"),
    "Punarvasu": ("Aditi", "Bow and quiver", "renewal, optimism, returning to safety"),
    "Pushya": ("Brihaspati", "Cow's udder / lotus", "nurturing, considered the most auspicious nakshatra"),
    "Ashlesha": ("Nagas (serpents)", "Coiled serpent", "penetrating insight, hypnotic, can be manipulative"),
    "Magha": ("Pitrs (ancestors)", "Royal throne", "ancestral pride, natural leadership, legacy-focused"),
    "Purva Phalguni": ("Bhaga", "Front legs of a bed", "pleasure-seeking, relaxed, creative"),
    "Uttara Phalguni": ("Aryaman", "Back legs of a bed", "generous, contractual, genuinely helpful"),
    "Hasta": ("Savitar", "Hand", "skillful hands, clever, resourceful"),
    "Chitra": ("Tvashtar/Vishwakarma", "Bright jewel", "creative, brilliant, image-conscious"),
    "Swati": ("Vayu", "Young shoot in the wind", "independent, adaptable, needs freedom"),
    "Vishakha": ("Indra-Agni", "Triumphal archway", "determined, goal-driven, can be impatient"),
    "Anuradha": ("Mitra", "Lotus", "devoted, cooperative, disciplined in relationships"),
    "Jyeshtha": ("Indra", "Circular amulet/umbrella", "protective senior figure, responsibility, some isolation"),
    "Mula": ("Nirriti", "Bundle of roots", "gets to the root of things; destroys to rebuild"),
    "Purva Ashadha": ("Apas", "Fan/tusk", "invincible determination, early advantage"),
    "Uttara Ashadha": ("Vishvadevas", "Elephant tusk", "enduring victory, long-term ethics"),
    "Shravana": ("Vishnu", "Ear / three footprints", "good listener, learns by hearing, connector"),
    "Dhanishta": ("Vasus", "Drum", "rhythmic, wealth-oriented, musical/generous"),
    "Shatabhisha": ("Varuna", "Empty circle", "secretive healer, researcher, truth-seeker"),
    "Purva Bhadrapada": ("Aja Ekapada", "Front of funeral cot / sword", "intense spiritual fire, fierce transformation"),
    "Uttara Bhadrapada": ("Ahir Budhnya", "Back of funeral cot", "deep wisdom, quiet strength"),
    "Revati": ("Pushan", "Fish", "compassionate guide, safe passage for others"),
}

def get_dignity(pname):
    if pname not in planet_data:
        return []
    sign = planet_data[pname]["sign"]
    deg = planet_data[pname]["degree"]
    flags = []
    if pname in OWN_SIGNS and sign in OWN_SIGNS[pname]:
        flags.append("own sign")
    if pname in EXALTATION and sign == EXALTATION[pname][0]:
        closeness = abs(deg - EXALTATION[pname][1])
        flags.append("exalted (near-exact)" if closeness < 3 else "exalted")
    if pname in DEBILITATION and sign == DEBILITATION[pname]:
        flags.append("debilitated")
    if pname in COMBUSTION_ORB and pname != "Sun":
        sun_lon = planet_data["Sun"]["sidereal_lon"]
        p_lon = planet_data[pname]["sidereal_lon"]
        angle = min(abs(sun_lon - p_lon), 360 - abs(sun_lon - p_lon))
        if angle <= COMBUSTION_ORB[pname]:
            flags.append("combust")
    return flags

dignity_map = {p: get_dignity(p) for p in CLASSICAL_7}

def navamsa_sign(sidereal_lon_val):
    idx = int(sidereal_lon_val * 3 / 10) % 12
    return SIGNS[idx]

navamsa_map = {p: navamsa_sign(planet_data[p]["sidereal_lon"]) for p in planet_data}
navamsa_asc = navamsa_sign(asc_sid)

def d10_sign(sidereal_lon_val):
    """Dashamsa (D10) - the career chart. Each sign is cut into 10 equal 3-degree slices."""
    sign_idx = int(sidereal_lon_val // 30)
    deg_in_sign = sidereal_lon_val % 30
    part = int(deg_in_sign // 3)  # which of the 10 slices, 0-9
    if sign_idx % 2 == 0:  # odd sign (Aries is the 1st/odd sign, index 0)
        start = sign_idx
    else:  # even sign - counting starts 9 signs ahead
        start = (sign_idx + 8) % 12
    d10_idx = (start + part) % 12
    return SIGNS[d10_idx]

d10_map = {p: d10_sign(planet_data[p]["sidereal_lon"]) for p in planet_data}
d10_asc = d10_sign(asc_sid)

def d7_sign(sidereal_lon_val):
    """Saptamsa (D7) - the children chart. Each sign is cut into 7 equal slices (~4.29 degrees each)."""
    sign_idx = int(sidereal_lon_val // 30)
    deg_in_sign = sidereal_lon_val % 30
    part = int(deg_in_sign // (30 / 7))  # which of the 7 slices, 0-6
    if sign_idx % 2 == 0:  # odd sign (Aries is the 1st/odd sign, index 0) - count starts from the same sign
        start = sign_idx
    else:  # even sign - count starts from the 7th sign from it
        start = (sign_idx + 6) % 12
    d7_idx = (start + part) % 12
    return SIGNS[d7_idx]

d7_map = {p: d7_sign(planet_data[p]["sidereal_lon"]) for p in planet_data}
d7_asc = d7_sign(asc_sid)

# Short sign "flavor" used to give D9/D7 ascendants an actual reading instead of just naming the sign
SIGN_FLAVOR = {
    "Aries": "bold and direct",
    "Taurus": "steady and grounded",
    "Gemini": "curious and communicative",
    "Cancer": "nurturing and emotionally attuned",
    "Leo": "warm, expressive, and generous",
    "Virgo": "thoughtful and detail-focused",
    "Libra": "harmony-seeking and diplomatic",
    "Scorpio": "intense and deeply loyal",
    "Sagittarius": "free-spirited and honest",
    "Capricorn": "committed and traditional",
    "Aquarius": "independent and unconventional",
    "Pisces": "gentle, imaginative, and compassionate",
}

karaka_order = sorted(CLASSICAL_7, key=lambda p: planet_data[p]["degree"], reverse=True)
atmakaraka = karaka_order[0]
amatyakaraka = karaka_order[1]

yogas_found = []

MAHAPURUSHA = {"Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa", "Venus": "Malavya", "Saturn": "Sasa"}
MAHAPURUSHA_TRAIT = {
    "Mars": "confidence, drive, and physical courage",
    "Mercury": "sharp, quick thinking and communication skill",
    "Jupiter": "wisdom, optimism, and good judgment",
    "Venus": "charm, taste, and ease in relationships",
    "Saturn": "discipline, patience, and staying power",
}
for pname, yoga_name in MAHAPURUSHA.items():
    house = planet_data[pname]["house"]
    dign = dignity_map[pname]
    if house in [1, 4, 7, 10] and ("own sign" in dign or "exalted" in dign or "exalted (near-exact)" in dign):
        if "combust" not in dign:
            yogas_found.append(f"You have a strong, natural gift for {MAHAPURUSHA_TRAIT[pname]}.")

moon_idx_ = planet_data["Moon"]["sign_idx"]
jup_idx_ = planet_data["Jupiter"]["sign_idx"]
house_from_moon = (jup_idx_ - moon_idx_) % 12 + 1
if house_from_moon in [1, 4, 7, 10]:
    yogas_found.append("You tend to carry a reputation for wisdom and calm authority — people naturally trust your judgment.")

if planet_data["Moon"]["sign"] == planet_data["Mars"]["sign"]:
    yogas_found.append("You have a knack for making money through drive and hustle — real estate or unconventional ventures suit you especially well.")

rahu_idx_ = planet_data["Rahu"]["sign_idx"]
ketu_idx_ = planet_data["Ketu"]["sign_idx"]
def arc_forward(start_idx, end_idx):
    out = []
    i = start_idx
    while i != end_idx:
        out.append(i)
        i = (i + 1) % 12
    return out
arc_a = set(arc_forward(rahu_idx_, ketu_idx_))
arc_b = set(arc_forward(ketu_idx_, rahu_idx_))
classical_signs = {planet_data[p]["sign_idx"] for p in CLASSICAL_7}
if classical_signs.issubset(arc_a) or classical_signs.issubset(arc_b):
    yogas_found.append("Your whole chart's planets cluster on one side of the sky — often read as a 'life feels unusually intense or fated' theme. Not a life sentence, just a flavor some astrologers watch for.")

MANGLIK_HOUSES = [1, 2, 4, 7, 8, 12]
mars_house_lagna = planet_data["Mars"]["house"]
mars_house_moon = (planet_data["Mars"]["sign_idx"] - moon_idx_) % 12 + 1
manglik_from = []
if mars_house_lagna in MANGLIK_HOUSES:
    manglik_from.append("Lagna")
if mars_house_moon in MANGLIK_HOUSES:
    manglik_from.append("Moon")
if manglik_from:
    severity = "some" if len(manglik_from) == 1 else "notable"
    mitigant = ""
    if planet_data["Mars"]["sign"] in ["Aries", "Scorpio", "Capricorn"]:
        mitigant = " Mars is strongly placed here too, which traditionally softens this."
    yogas_found.append(f"There's {severity} extra friction or intensity around relationships in your chart — it's a well-known and pretty debated pattern, so most astrologers weigh it alongside everything else rather than treating it as a red flag on its own.{mitigant}")

second_from_moon_idx = (moon_idx_ + 1) % 12
twelfth_from_moon_idx = (moon_idx_ - 1) % 12
others = [p for p in CLASSICAL_7 if p != "Moon"]
conjunct_moon = any(planet_data[p]["sign_idx"] == moon_idx_ for p in others)
adjacent_moon = any(planet_data[p]["sign_idx"] in [second_from_moon_idx, twelfth_from_moon_idx] for p in others)
if not conjunct_moon and not adjacent_moon:
    yogas_found.append("You may sometimes feel emotionally unsupported or overly self-reliant — this is a common pattern and easily offset by other parts of your chart, so don't read too much into it alone.")

lord_2 = house_lords[2]
lord_11 = house_lords[11]
if lord_2 and lord_11:
    h2 = planet_data[lord_2]["house"] if lord_2 in planet_data else None
    h11 = planet_data[lord_11]["house"] if lord_11 in planet_data else None
    if h2 == 11 or h11 == 2 or (h2 is not None and h2 == h11):
        yogas_found.append("You have a solid, standard wealth-building pattern — steady accumulation over time rather than sudden windfalls.")

for pname in CLASSICAL_7:
    if "debilitated" in dignity_map[pname]:
        debil_sign = DEBILITATION[pname]
        dispositor = SIGN_RULERS[debil_sign]
        if dispositor in planet_data:
            dispositor_house = planet_data[dispositor]["house"]
            if dispositor_house in [1, 4, 7, 10]:
                yogas_found.append(f"One area of natural weakness in your chart ({pname}-related) actually has a built-in reversal — it's more likely to turn into a late-blooming strength than stay a weak point.")

# =======================================================================
# RAJA YOGA, YOGAKARAKA & FUNCTIONAL BENEFIC/MALEFIC
# (Simple idea: houses 1,4,7,10 = "power" houses. Houses 1,5,9 = "luck"
#  houses. Houses 6,8,12 = "hard" houses. Whoever rules these tells you
#  a lot about which planets are working for you.)
# =======================================================================

KENDRA_HOUSES = {1, 4, 7, 10}    # power / action houses
TRIKONA_HOUSES = {1, 5, 9}       # luck / fortune houses
DUSTHANA_HOUSES = {6, 8, 12}     # hard / obstacle houses

planet_houses_ruled = {}
for h, lord in house_lords.items():
    if lord:
        planet_houses_ruled.setdefault(lord, []).append(h)

def functional_nature(pname):
    """Kid-simple classification of whether a planet tends to help or challenge this chart."""
    ruled = planet_houses_ruled.get(pname, [])
    if not ruled:
        return "neutral"
    # Yogakaraka is specifically a planet ruling a "pure" power house (4/7/10) AND a
    # "pure" luck house (5/9) at once. House 1 counts as both by default, so it's
    # deliberately excluded here - otherwise any planet ruling house 1 plus anything
    # else (even a difficult house like 6/8/12) would falsely qualify.
    has_pure_kendra = any(h in {4, 7, 10} for h in ruled)
    has_pure_trikona = any(h in {5, 9} for h in ruled)
    has_lagna = 1 in ruled
    has_dusthana = any(h in DUSTHANA_HOUSES for h in ruled)
    if has_pure_kendra and has_pure_trikona:
        return "yogakaraka"
    if has_pure_trikona or has_lagna:
        return "good"
    if has_dusthana:
        return "challenging"
    if has_pure_kendra:
        return "steady"
    return "neutral"

NATURE_TEXT = {
    "yogakaraka": "{p} is your luckiest planet by far — when {p} is doing well in your life, a lot of good things tend to follow.",
    "good": "{p} is a helpful planet for you — it tends to bring good things your way.",
    "steady": "{p} is a steady planet for you — it helps you get things done, even if it's not extra lucky.",
    "challenging": "{p} is a tougher planet for you — it can bring extra effort, delays, or lessons before things work out.",
    "neutral": "{p} plays a quiet, background role for you.",
}

planet_nature_map = {p: functional_nature(p) for p in CLASSICAL_7}

# Raja Yoga: a "power" house ruler and a "luck" house ruler working together
kendra_lords = {house_lords[h] for h in KENDRA_HOUSES if house_lords[h]}
trikona_lords = {house_lords[h] for h in TRIKONA_HOUSES if house_lords[h]}
pairs_checked = set()
same_house_group = set()  # planets found conjunct as part of a Raja Yoga - collapsed into one message
for kl in kendra_lords:
    for tl in trikona_lords:
        if kl == tl:
            continue
        pair_key = frozenset([kl, tl])
        if pair_key in pairs_checked:
            continue
        pairs_checked.add(pair_key)
        if kl in planet_data and tl in planet_data:
            same_house = planet_data[kl]["house"] == planet_data[tl]["house"]
            exchange = (planet_data[kl]["sign"] in OWN_SIGNS.get(tl, [])) and (planet_data[tl]["sign"] in OWN_SIGNS.get(kl, []))
            if same_house:
                same_house_group.update([kl, tl])
            elif exchange:
                yogas_found.append(f"Two of your chart's key planets ({kl} and {tl}) are quietly backing each other up from a distance — a classic pattern for rising status over time.")
if same_house_group:
    names = ", ".join(sorted(same_house_group))
    yogas_found.append(f"{names} are all working together in one area of your chart — a strong combination for success, status, and reputation.")

# Yogakaraka planets are already surfaced in plainer language under /luckyplanets,
# so we don't repeat them here.

sade_sati_status = None
sade_sati_phase_label = None
if "Saturn" in current_positions:
    transit_saturn_idx = current_positions["Saturn"]["sign_idx"]
    diff = (transit_saturn_idx - moon_idx_) % 12
    if diff == 11:
        sade_sati_phase_label = "Rising phase (1st of 3) of Sade Sati"
        sade_sati_status = f"{sade_sati_phase_label} is active right now."
    elif diff == 0:
        sade_sati_phase_label = "Peak phase (2nd of 3) of Sade Sati"
        sade_sati_status = f"{sade_sati_phase_label} is active right now - traditionally the most intense stretch."
    elif diff == 1:
        sade_sati_phase_label = "Setting phase (3rd of 3) of Sade Sati"
        sade_sati_status = f"{sade_sati_phase_label} is active right now - traditionally the pressure starts easing."
    else:
        sade_sati_status = "Not currently in a Sade Sati window."

# =======================================================================
# SECTION 4: PLAIN-ENGLISH GENERATOR
# =======================================================================

BODY_PARTS = {
    "Aries": "head and face",
    "Taurus": "throat and neck",
    "Gemini": "shoulders, arms, and lungs",
    "Cancer": "chest and stomach",
    "Leo": "heart and spine",
    "Virgo": "intestines and nervous system",
    "Libra": "kidneys and lower back",
    "Scorpio": "reproductive system",
    "Sagittarius": "hips and liver",
    "Capricorn": "knees and bones",
    "Aquarius": "ankles and circulation",
    "Pisces": "feet and lymphatic system"
}

def generate_plain_english():
    report = {}
    
    # --- HEALTH ---
    health_texts = []
    sixth_sign_idx = (asc_idx + 5) % 12
    sixth_sign = SIGNS[sixth_sign_idx]
    health_area = BODY_PARTS[sixth_sign]
    health_texts.append(f"Your body's tendency area to watch is the {health_area} — this doesn't mean something is wrong, just that this is where your system is most sensitive and needs regular attention.")
    
    first_lord = house_lords[1]
    first_lord_data = planet_data[first_lord] if first_lord and first_lord in planet_data else None
    if first_lord_data:
        house_pos = first_lord_data["house"]
        vitality_texts = {
            1: "Your energy is naturally self-sufficient — you tend to bounce back quickly from illness or fatigue.",
            2: "Your vitality is tied to what you eat and how you speak — paying attention to nutrition and avoiding toxic communication keeps you healthy.",
            3: "Physical movement and exercise are essential for your health — when you're inactive, your energy drops noticeably.",
            4: "Your health is deeply connected to your emotional state and home environment — stress at home hits your body first.",
            5: "You have strong recuperative powers — your body is good at healing itself when you give it rest.",
            6: "You're prone to health flare-ups that come and go — your body is sensitive to seasonal changes.",
            7: "Your health responds to relationships — being in bad company or a stressful partnership affects your physical state.",
            8: "You have deep reserves of energy that you can call on in emergencies, but you need more recovery time than others.",
            9: "Your health improves when you travel or follow a spiritual practice — physical and philosophical movement are linked for you.",
            10: "Your health is tied to your career and daily routine — stress from work shows up as physical tension.",
            11: "You recover faster when surrounded by friends and community — isolation is bad for your health.",
            12: "You need more sleep and quiet than most people — your system recharges best in solitude."
        }
        health_texts.append(vitality_texts.get(house_pos, "Your health is generally stable with no major flags."))
    
    if planet_data["Saturn"]["sign"] in ["Capricorn", "Aquarius"]:
        health_texts.append("Your bones and joints need consistent care over the long term — not a crisis, just something to keep an eye on as you age. Regular movement and staying active will serve you well here.")
    
    report["health"] = health_texts
    
    # --- WEALTH ---
    wealth_texts = []
    second_lord = house_lords[2]
    eleventh_lord = house_lords[11]
    second_lord_house = planet_data[second_lord]["house"] if second_lord and second_lord in planet_data else None
    eleventh_lord_house = planet_data[eleventh_lord]["house"] if eleventh_lord and eleventh_lord in planet_data else None
    
    if second_lord_house:
        second_texts = {
            1: "Your money comes directly through your own efforts and initiative — you're self-made when it comes to wealth.",
            2: "You have natural ability to accumulate and hold onto money — savings comes relatively easily to you.",
            3: "Your wealth builds through communication, writing, or selling — your words have monetary value.",
            4: "Money comes through property, family resources, or things tied to home and land.",
            5: "Your wealth is tied to creativity, intelligence, or speculative ventures — you can make money from ideas.",
            6: "Money comes through service, healthcare, or solving problems for others — you earn by helping.",
            7: "Your wealth is tied to partnerships and other people — business partners or a spouse contribute to your finances.",
            8: "Your wealth comes through others' resources — inheritance, insurance, or shared finances play a big role.",
            9: "You have luck in financial matters — money comes through fortunate timing or connections.",
            10: "Your career is your main source of wealth — professional success drives financial growth.",
            11: "You have strong income flow from multiple sources — money tends to come from different directions.",
            12: "Money flows out as fast as it comes in — you spend on travel, spirituality, or helping others."
        }
        wealth_texts.append(second_texts.get(second_lord_house, "Your ability to build savings is steady and reliable."))
    
    if eleventh_lord_house:
        eleventh_texts = {
            1: "Your income comes through your personal brand and identity — you are your own source of wealth.",
            2: "Your income grows through saving and financial planning — steady accumulation is your path.",
            3: "Your income comes through communication, media, or skills involving your hands and voice.",
            4: "Your income is tied to property, vehicles, or family businesses — tangible assets bring returns.",
            5: "Your income comes through creativity, speculation, or your children's success.",
            6: "Your income comes through service, law, or solving disputes — you earn by resolving problems.",
            7: "Your income comes through partnerships and relationships — other people bring opportunities.",
            8: "Your income comes through other people's money — commissions, investments, or shared ventures.",
            9: "Your income is tied to travel, teaching, or foreign connections — global opportunities bring wealth.",
            10: "Your income comes from your career and reputation — professional advancement equals financial growth.",
            11: "Your income flows from multiple sources — you have diverse earning opportunities.",
            12: "Your income comes through charitable work, spirituality, or remote work — unconventional paths bring money."
        }
        wealth_texts.append(eleventh_texts.get(eleventh_lord_house, "Your income tends to come from consistent, reliable sources."))
    
    fifth_lord = house_lords[5]
    fifth_lord_house = planet_data[fifth_lord]["house"] if fifth_lord and fifth_lord in planet_data else None
    if fifth_lord_house:
        spec_texts = {
            1: "Your speculative instincts are sharp — you have good intuition for high-risk moves, but don't over-rely on it.",
            2: "You tend to play it safe with risks — you prefer sure things over gambles.",
            3: "You take calculated risks in communication and media — your bets are on your own skills.",
            4: "You speculate on property and real estate — that's your most comfortable risk area.",
            5: "You have strong speculative instincts — you can make money from quick decisions if you study first.",
            6: "You avoid risk unless there's a clear benefit — you're careful with gambling.",
            7: "You speculate through partnerships — you tend to follow others into risk.",
            8: "You take big risks with other people's money — leverage is your thing.",
            9: "You have luck on your side with risks — but don't mistake luck for skill.",
            10: "You speculate through your career — professional risks pay off for you.",
            11: "You make money through speculation — it's a genuine income source for you.",
            12: "You lose money when you speculate — it's just not your area."
        }
        wealth_texts.append(f"For quick, high-risk moves (like stocks or crypto): {spec_texts.get(fifth_lord_house, 'The charts are neutral here — you\'d need to study carefully to have a chance.')}")
    
    report["wealth"] = wealth_texts
    
    # --- RELATIONSHIPS ---
    relationship_texts = []
    seventh_lord = house_lords[7]
    seventh_lord_house = planet_data[seventh_lord]["house"] if seventh_lord and seventh_lord in planet_data else None
    if seventh_lord_house:
        rel_texts = {
            1: "You attract relationships that feel like 'home' — you gravitate toward independent people who don't crowd you.",
            2: "You're attracted to people with resources or stability — financial security matters to you in a partner.",
            3: "Communication is the foundation of your relationships — you need a partner who can talk things through.",
            4: "You want a partner who makes you feel emotionally safe — home and comfort are priorities.",
            5: "You're attracted to creative, dramatic people — passion and playfulness matter.",
            6: "You sometimes attract relationships that feel like work — you may take on a caretaker or problem-solver role.",
            7: "You do best in committed relationships — you're naturally wired for partnership.",
            8: "Relationships are intense for you — deep emotional bonding is important.",
            9: "You attract partners from different backgrounds or countries — travel or philosophy brings you together.",
            10: "Career and relationships are linked for you — you may meet partners through work.",
            11: "Friends often become partners for you — relationships grow from social circles.",
            12: "You're private about relationships — you keep your love life separate from your public life."
        }
        relationship_texts.append(rel_texts.get(seventh_lord_house, "Your relationship style is balanced and cooperative."))
    
    mars_house = planet_data["Mars"]["house"]
    if mars_house in [1, 4, 7, 10]:
        relationship_texts.append("You bring strong energy into relationships — you're not passive or indecisive. This can be magnetic, but can also feel intense if your partner prefers more subtlety.")
    elif mars_house in [6, 8, 12]:
        relationship_texts.append("You tend to be cautious in relationships — you don't rush in, and you prefer to observe before committing.")

    # Venus is the classical significator (karaka) for love, attraction, and romantic ease -
    # its condition adds a layer beyond just the 7th house lord.
    venus_dign = dignity_map.get("Venus", [])
    if "exalted" in venus_dign or "exalted (near-exact)" in venus_dign:
        relationship_texts.append("Venus — the planet astrologers use as the significator of love and attraction — is exalted in your chart. This is traditionally read as a strong natural ease with romance, charm, and being genuinely liked by partners.")
    elif "own sign" in venus_dign:
        relationship_texts.append("Venus is in its own sign in your chart, which is traditionally read as a comfortable, self-assured relationship to love — you tend to know what you want in a partner and don't compromise your standards easily.")
    elif "debilitated" in venus_dign:
        relationship_texts.append("Venus is debilitated in your chart, which is traditionally read as needing more conscious effort to build romantic confidence or trust — often something that eases significantly with age and experience rather than a fixed trait.")
    elif "combust" in venus_dign:
        relationship_texts.append("Venus is combust (sitting very close to the Sun) in your chart — traditionally read as your own identity or ego sometimes overshadowing your romantic needs, making it easy to lose sight of what you want in a relationship while focused on other priorities.")
    else:
        relationship_texts.append("Venus isn't under any major strain in your chart, which is generally a steady, unremarkable sign for how you handle love and attraction — no big flags either way.")

    # Navamsa (D9) - the chart classically used specifically to check marriage, not just relationships in general.
    d9_flavor = SIGN_FLAVOR.get(navamsa_asc, "a style that develops with experience")
    relationship_texts.append(f"There's also a \"zoomed in\" marriage chart called the Navamsa (D9) — astrologers use it specifically to check how a relationship holds up once things get serious, on top of what your main chart shows about dating and attraction. In yours, the rising sign is {navamsa_asc}, which adds a note of being {d9_flavor} once you're actually committed to someone.")

    report["relationships"] = relationship_texts
    
    # --- CHILDREN & CREATIVITY ---
    children_texts = []
    fifth_lord_data = planet_data[fifth_lord] if fifth_lord and fifth_lord in planet_data else None
    if fifth_lord_data:
        fifth_house = fifth_lord_data["house"]
        child_texts = {
            1: "Your creative output is strongly tied to your identity — you express yourself through creative work.",
            2: "Your creativity is practical — you create things of value.",
            3: "Your creativity comes through your hands and voice — writing, art, or teaching.",
            4: "Your creativity is nourished by home and family — your children are central to your life.",
            5: "You have strong creative energy — you're naturally expressive.",
            6: "Your creativity solves problems — you're inventive in practical ways.",
            7: "Your creativity flows through partnerships — you create best with others.",
            8: "Your creativity is deep and transformative — you create work that has emotional weight.",
            9: "Your creativity is informed by wisdom — you create to share knowledge.",
            10: "Your creative work becomes your profession — you monetize your talent.",
            11: "Your creativity brings community — others are drawn to what you make.",
            12: "Your creativity is private — you create for yourself, not for an audience."
        }
        children_texts.append(child_texts.get(fifth_house, "Your creative path is there when you choose to pursue it."))

    # Jupiter is the classical significator (karaka) for children - its condition adds a layer
    # beyond just the 5th house lord.
    jupiter_dign = dignity_map.get("Jupiter", [])
    if "exalted" in jupiter_dign or "exalted (near-exact)" in jupiter_dign:
        children_texts.append("Jupiter — the planet astrologers use as the significator of children — is exalted in your chart. This is traditionally read as a favorable sign for ease and joy in this part of life.")
    elif "own sign" in jupiter_dign:
        children_texts.append("Jupiter is in its own sign in your chart, which is traditionally read as a stable, comfortable placement for matters relating to children.")
    elif "debilitated" in jupiter_dign:
        children_texts.append("Jupiter is debilitated in your chart, which traditional astrologers read as a sign that this area of life may need more patience or come with delayed timing — this is commonly offset by other factors elsewhere in the chart, so it's a caution, not a verdict.")
    elif "combust" in jupiter_dign:
        children_texts.append("Jupiter is combust (sitting very close to the Sun) in your chart — traditionally read as this area of life being somewhat overshadowed by career or personal ambition at points, rather than a fixed outcome.")
    else:
        children_texts.append("Jupiter isn't under any major strain in your chart, which is generally a steady, unremarkable sign for this part of life — no big flags either way.")

    # Saptamsa (D7) - the chart classically used specifically for children, the same way D9 is used for marriage.
    d7_flavor = SIGN_FLAVOR.get(d7_asc, "a style that develops over time")
    children_texts.append(f"There's also a \"zoomed in\" children chart called the Saptamsa (D7) — astrologers use it specifically for this topic, the same way the D9 is used for marriage. In yours, the rising sign is {d7_asc}, which adds a note of being {d7_flavor} in how this part of life tends to unfold.")

    report["children"] = children_texts
    
    # --- CAREER ---
    career_texts = []
    tenth_lord = house_lords[10]
    tenth_lord_house = planet_data[tenth_lord]["house"] if tenth_lord and tenth_lord in planet_data else None
    if tenth_lord_house:
        career_texts_by_house = {
            1: "Your career is tied to your personal identity — you're most successful when you're 'being yourself' at work.",
            2: "Your career involves money, resources, or finance — you're good at managing what others entrust to you.",
            3: "Your career involves communication, writing, or skills with your hands and voice — you're a communicator.",
            4: "Your career is tied to home, property, or family legacy — working from home suits you well.",
            5: "Your career involves creativity, teaching, or entertainment — you shine when you're in the spotlight.",
            6: "Your career involves service, healthcare, or solving problems — you're a fixer.",
            7: "Your career involves partnerships or client relationships — other people are essential to your work.",
            8: "Your career involves other people's resources — finance, investments, or shared ventures.",
            9: "Your career involves teaching, travel, or international connections — global paths suit you.",
            10: "Your career is your identity — you're a professional through and through.",
            11: "Your career involves large networks, groups, or mass audiences — you thrive with a wide reach.",
            12: "Your career involves spirituality, research, or remote work — you work best in solitude."
        }
        career_texts.append(career_texts_by_house.get(tenth_lord_house, "Your career path is steady and builds over time."))
    
    saturn_house = planet_data["Saturn"]["house"]
    if saturn_house in [1, 4, 7, 10]:
        career_texts.append("Your career path is one of steady, long-term building — success comes late and lasts long. You're not an overnight success type, but what you build will last.")
    elif saturn_house in [2, 5, 9, 11]:
        career_texts.append("Your career has opportunities for accelerated success, but you need to avoid shortcuts and take the consistent path.")
    
    tenth_sign_idx = (asc_idx + 9) % 12
    tenth_sign = SIGNS[tenth_sign_idx]
    career_natures = {
        "Aries": "You're wired for leadership and pioneering roles — you need to be out front.",
        "Taurus": "You're wired for stability and practical work — building things that last suits you.",
        "Gemini": "You're wired for communication and variety — you need mental stimulation in work.",
        "Cancer": "You're wired for care and nurture — roles that help others feel safe suit you.",
        "Leo": "You're wired for creativity and expression — you need to be seen and recognized.",
        "Virgo": "You're wired for service and precision — you thrive when things are well-organized.",
        "Libra": "You're wired for partnership and diplomacy — you work best with others.",
        "Scorpio": "You're wired for investigation and depth — you like uncovering what's hidden.",
        "Sagittarius": "You're wired for teaching and exploration — freedom in work is essential.",
        "Capricorn": "You're wired for responsibility and structure — you're a natural leader.",
        "Aquarius": "You're wired for innovation and groups — you're ahead of your time.",
        "Pisces": "You're wired for creativity and compassion — you work best when you can serve."
    }
    career_texts.append(f"You're naturally wired for: {career_natures.get(tenth_sign, 'a career that evolves over time and builds gradually.')}")
    d10_flavor = career_natures.get(d10_asc, "a career that evolves over time and builds gradually.")
    d10_lord = SIGN_RULERS.get(d10_asc)
    d10_lord_house = planet_data[d10_lord]["house"] if d10_lord in planet_data else None
    consistency_note = ""
    if d10_lord_house in [1, 4, 7, 10]:
        consistency_note = f" And the ruler of that D10 sign, {d10_lord}, is itself sitting strong in your main chart — a good sign that this zoomed-in reading and your main career picture agree with each other."
    career_texts.append(f"Astrologers also use a special \"zoomed in\" career chart called the D10. In yours, the rising sign is {d10_asc}, which layers on: {d10_flavor}{consistency_note}")

    report["career"] = career_texts
    
    # --- TIMING ---
    timing_texts = []

    def fmt_date(dt):
        return dt.strftime("%B %Y")

    antar_meaning = {
        "Sun": "your core identity and self-expression",
        "Moon": "your emotions and home life",
        "Mars": "your energy, action, and physical drive",
        "Mercury": "your communication and learning",
        "Jupiter": "expansion, growth, and opportunities",
        "Venus": "relationships, beauty, and money",
        "Saturn": "discipline, structure, and long-term building",
        "Rahu": "ambition, obsession, and unconventional paths",
        "Ketu": "detachment, spirituality, and letting go"
    }

    maha_start_str = fmt_date(dasha_now["maha_start"])
    maha_end_str = fmt_date(dasha_now["maha_end"])
    maha_elapsed_y = dasha_now["maha_elapsed_years"]
    maha_remaining_y = dasha_now["maha_remaining_years"]
    timing_texts.append(f"You're currently in your {current_maha} Mahadasha — think of it as the big chapter of your life right now. It started {maha_start_str} and runs until {maha_end_str}. You're about {maha_elapsed_y:.1f} years into it, with about {maha_remaining_y:.1f} years left.")

    antar_start_str = fmt_date(dasha_now["antar_start"])
    antar_end_str = fmt_date(dasha_now["antar_end"])
    antar_elapsed_y = dasha_now["antar_elapsed_years"]
    antar_remaining_y = dasha_now["antar_remaining_years"]
    timing_texts.append(f"Inside that chapter, you're in a shorter {current_antar} Antardasha (a sub-chapter) running from {antar_start_str} to {antar_end_str} — about {antar_elapsed_y:.1f} years in, {antar_remaining_y:.1f} years left. Right now, the focus is on {antar_meaning.get(current_antar, 'a specific area of your life')}.")

    # --- Difficult-period framing: which Dashas are classically "harder", why, and how to work with them ---
    difficulty_notes = []
    CHALLENGE_WHY = {
        "Saturn": "Saturn periods are classically read as discipline, delay, and slow, hard-won progress — not disaster, but they rarely feel easy while you're in them.",
        "Rahu": "Rahu periods are classically read as intense ambition, obsession, or chasing something outside your comfort zone — exciting, but often destabilizing.",
        "Ketu": "Ketu periods are classically read as detachment and letting go — things you were holding onto may fall away, which can feel like loss even when it's really release.",
        "Mars": "Mars periods are classically read as conflict, urgency, and sudden action — good for courage, harder on patience."
    }
    if current_maha in CHALLENGING_DASHA_LORDS:
        difficulty_notes.append(f"Worth knowing: your current Mahadasha lord, {current_maha}, is one of the four planets Vedic astrology treats as more karmic or testing (Saturn, Rahu, Ketu, and Mars are the four). {CHALLENGE_WHY[current_maha]}")
    if current_maha == eighth_lord:
        difficulty_notes.append(f"Also — {current_maha} happens to rule your 8th house (sudden change, hidden problems, transformation) in your specific chart, so this period can bring things up that were previously hidden or on hold.")
    if sade_sati_status and "Not currently" not in sade_sati_status:
        difficulty_notes.append(f"You're also currently in the {sade_sati_phase_label} — Saturn is transiting close to your birth Moon right now, a roughly 7.5-year window overall that's traditionally linked to extra pressure, responsibility, and life lessons.")
    if difficulty_notes:
        timing_texts.extend(difficulty_notes)
        timing_texts.append("None of this means something bad is guaranteed to happen. Vedic astrology treats these periods as tests, not a fixed sentence — the traditional advice is to stay consistent, avoid big risky decisions during the toughest stretch of the period, and treat the extra effort as something you're working through rather than stuck in. Some practitioners also suggest routine, low-stakes steps like charity, quiet consistency in daily habits, or intentional rest during the peak of a hard period — but the biggest lever is just steady, deliberate effort rather than passive waiting.")
    else:
        timing_texts.append("Neither your current Mahadasha nor Antardasha lord is one of the traditionally \"harder\" planets (Saturn, Rahu, Ketu, Mars), so this isn't read as an especially testing stretch overall.")

    for pname in ["Saturn", "Jupiter", "Rahu"]:
        if pname in current_positions and pname in planet_data:
            transit_house = (current_positions[pname]["sign_idx"] - asc_idx) % 12 + 1
            
            if pname == "Saturn":
                area_map = {
                    1: "your personal identity and self-image",
                    2: "your money and values",
                    3: "your communication and short travel",
                    4: "your home and emotional base",
                    5: "your creativity and self-expression",
                    6: "your health and daily work",
                    7: "your relationships and partnerships",
                    8: "your shared resources and transformation",
                    9: "your education and long-distance travel",
                    10: "your career and public reputation",
                    11: "your friendships and goals",
                    12: "your spirituality and solitude"
                }
                area = area_map.get(transit_house, "a life area")
                timing_texts.append(f"There's a major long-term influence around {area} right now — this is a 2.5-year theme that asks for patience and steady effort.")
            
            elif pname == "Jupiter":
                area_map = {
                    1: "your personal identity",
                    2: "your money and values",
                    3: "your communication and learning",
                    4: "your home and family",
                    5: "your creativity and children",
                    6: "your health and daily work",
                    7: "your relationships",
                    8: "your shared resources",
                    9: "your education and travel",
                    10: "your career and reputation",
                    11: "your friendships and networks",
                    12: "your spirituality and solitude"
                }
                area = area_map.get(transit_house, "a life area")
                timing_texts.append(f"There's an expanding, lucky influence around {area} — this is a good time to grow in that area, but don't overreach (1-year theme).")
    
    report["timing"] = timing_texts
    
    # --- STRENGTHS & GROWTH AREAS ---
    strong_texts = []
    weak_texts = []

    # Check if 1st and 10th lords are in kendras (1,4,7,10)
    first_lord_house = planet_data[house_lords[1]]["house"] if house_lords[1] in planet_data else None
    tenth_lord_house = planet_data[house_lords[10]]["house"] if house_lords[10] in planet_data else None

    if first_lord_house and first_lord_house in [1,4,7,10] and tenth_lord_house and tenth_lord_house in [1,4,7,10]:
        strong_texts.append("You're a natural builder — you have a strong sense of direction in life and the energy to pursue it.")

    # Sun-Moon relationship
    sun_house = planet_data["Sun"]["house"]
    moon_house = planet_data["Moon"]["house"]
    if sun_house == moon_house:
        strong_texts.append("Your identity and mind work together seamlessly — what you think and who you are align strongly.")
    elif abs(sun_house - moon_house) == 7:
        weak_texts.append("There's a tension between what you want and how you feel — it drives you to achieve, but it can also be exhausting.")
    else:
        strong_texts.append("Your mind and identity operate somewhat independently — you're complex and think differently from how you present.")

    OWN_SIGNS_7 = {
        "Sun": ["Leo"], "Moon": ["Cancer"], "Mars": ["Aries", "Scorpio"],
        "Mercury": ["Gemini", "Virgo"], "Jupiter": ["Sagittarius", "Pisces"],
        "Venus": ["Taurus", "Libra"], "Saturn": ["Capricorn", "Aquarius"]
    }
    DEBIL_SIGNS_7 = {
        "Sun": ["Libra"], "Moon": ["Scorpio"], "Mars": ["Cancer"],
        "Mercury": ["Pisces"], "Jupiter": ["Capricorn"], "Venus": ["Virgo"],
        "Saturn": ["Aries", "Leo"]
    }
    STRONG_TRAITS = {
        "Sun": "Your natural identity is strong and clear — you know who you are.",
        "Moon": "Your emotions are intense and stable — you feel things deeply.",
        "Mars": "Your energy and drive are powerful — you're naturally assertive.",
        "Mercury": "Your mind is sharp and quick — you're naturally intelligent and communicative.",
        "Jupiter": "Your wisdom and luck are amplified — you tend to attract fortunate outcomes.",
        "Venus": "Your charm and creativity are magnetic — you naturally attract beauty and love.",
        "Saturn": "Your discipline and resilience are exceptional — you don't give up."
    }
    WEAK_TRAITS = {
        "Saturn": "You may struggle with self-discipline or consistency — not because you lack willpower, but because structure doesn't come naturally to you. You'll need to deliberately build habits.",
        "Moon": "You may experience emotional fluctuations that feel outsized — learning emotional regulation will serve you well.",
        "Sun": "You may have moments of questioning your identity or direction — you're not a 'born leader' type, but you grow into leadership over time.",
        "Mars": "Your energy may feel blocked sometimes — you get frustrated when you can't act immediately. Learning patience is your challenge.",
        "Venus": "Your relationships may take more effort than they should — you're wired to give more than you receive, which can lead to imbalance.",
        "Jupiter": "You may be overly optimistic sometimes — you see the best in things and can be disappointed when reality doesn't match.",
        "Mercury": "You may overthink or analyze too much — learning when to trust your gut is important for you.",
    }

    for pname in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
        if pname not in planet_data:
            continue
        dign = dignity_map.get(pname, [])
        sign = planet_data[pname]["sign"]
        if "exalted" in dign or "exalted (near-exact)" in dign:
            strong_texts.append(f"{pname} is exalted in your chart — about as strong a placement as it can have. " + STRONG_TRAITS.get(pname, ""))
        elif sign in OWN_SIGNS_7.get(pname, []):
            strong_texts.append(STRONG_TRAITS.get(pname, f"Your {pname.lower()} energy is particularly strong."))
        elif sign in DEBIL_SIGNS_7.get(pname, []):
            weak_texts.append(WEAK_TRAITS.get(pname, f"Your {pname.lower()} energy needs more conscious effort."))
        elif "combust" in dign:
            weak_texts.append(f"{pname} is sitting very close to the Sun in your chart, which traditionally mutes its effect — you may need to consciously carve out space for what {pname.lower()} represents rather than expecting it to come naturally.")

    # Pull in the strongest and weakest functional planets (already computed above) as a quick summary
    top_planets = [p for p in CLASSICAL_7 if planet_nature_map[p] in ("yogakaraka", "good")]
    hard_planets = [p for p in CLASSICAL_7 if planet_nature_map[p] == "challenging"]
    if top_planets:
        strong_texts.append(f"{', '.join(top_planets)} tend to work in your favor across the board — lean into whatever they represent for you.")
    if hard_planets:
        weak_texts.append(f"{', '.join(hard_planets)} {'tends' if len(hard_planets) == 1 else 'tend'} to ask more effort and patience from you before things pay off.")

    # Fold in the two most talked-about doshas as short growth-area notes, without repeating the full detail from /yogas
    if manglik_from:
        weak_texts.append("Relationships may take a bit more patience or come with extra intensity at times — a well-known pattern, not a dealbreaker.")
    if not conjunct_moon and not adjacent_moon:
        weak_texts.append("You may lean toward handling things alone rather than asking for support — worth noticing if it starts to feel isolating.")

    if not strong_texts:
        strong_texts.append("Your chart shows a balanced, adaptable person with no extreme flags — you have the capacity to build a good life through consistent effort.")
    if not weak_texts:
        weak_texts.append("Nothing stands out as a major strain in your chart — no big growth areas flagged by the checks run here.")

    report["strengths"] = strong_texts
    report["weaknesses"] = weak_texts

    # --- YOGAS, DOSHAS ---
    yoga_texts = list(yogas_found) if yogas_found else ["Nothing unusual stood out in the checks run here — your chart doesn't carry any of the specific named patterns this tool looks for."]
    report["yogas"] = yoga_texts

    # --- PLANET NATURE (Lucky vs. Challenging planets for YOUR chart) ---
    nature_order = {"yogakaraka": 0, "good": 1, "steady": 2, "neutral": 3, "challenging": 4}
    ordered_planets = sorted(CLASSICAL_7, key=lambda p: nature_order[planet_nature_map[p]])
    nature_texts = [
        "Every planet rules one or two houses in your chart. Some of those houses are about luck, some are about action, and some are about hard lessons. Here's what that means for each planet, from most helpful to most challenging:"
    ]
    for p in ordered_planets:
        nature_texts.append(NATURE_TEXT[planet_nature_map[p]].format(p=p))
    good_planets = [p for p in CLASSICAL_7 if planet_nature_map[p] in ("yogakaraka", "good")]
    hard_planets = [p for p in CLASSICAL_7 if planet_nature_map[p] == "challenging"]
    if good_planets:
        nature_texts.append(f"In short: {', '.join(good_planets)} tend to work in your favor.")
    if hard_planets:
        nature_texts.append(f"And {', '.join(hard_planets)} {'tends' if len(hard_planets) == 1 else 'tend'} to ask more patience and effort from you before things pay off.")
    report["planet_nature"] = nature_texts

    # --- NAKSHATRA LORE ---
    deity, symbol, trait = NAKSHATRA_INFO.get(nakshatra, ("Unknown", "Unknown", "no data"))
    nak_texts = [
        f"Your birth star (Nakshatra) is {nakshatra}, pada {pada}, ruled by {nakshatra_lord}.",
        f"Presiding deity: {deity}. Symbol: {symbol}.",
        f"Traditional keynote traits for this nakshatra: {trait}.",
        f"Your Atmakaraka (soul-indicator planet, Jaimini system) is {atmakaraka} — this is read as the planet whose themes your life lessons revolve around most.",
        f"Your Amatyakaraka (career-guidance planet) is {amatyakaraka} — traditionally read for career/life-advisor direction.",
        f"Your Navamsa (D9) Ascendant is {navamsa_asc} — this chart is used specifically for marriage, dharma, and testing whether a planet's strength in the main chart holds up under pressure.",
        f"Your Dashamsa (D10) Ascendant is {d10_asc} — this is the special \"zoomed in\" chart just for career and work, used the same way the D9 is used for marriage."
    ]
    report["nakshatra_lore"] = nak_texts

    return report

# =======================================================================
# SECTION 5: DISPLAY FUNCTIONS
# =======================================================================

def display_raw_data():
    print("\n" + "="*70)
    print("SECTION A: RAW TECHNICAL DATA")
    print("="*70)
    print(f"\nBirth Data: {month}/{day}/{year} at {hour}:{minute:02d} (UTC{utc_offset_hours:+.1f})")
    print(f"Location: {lat:.4f}°N, {lon:.4f}°E")
    print(f"Julian Day (UT): {jd_ut:.4f}")
    print(f"Lahiri Ayanamsa: {ayanamsa:.4f}")
    print(f"\nAscendant: {asc_deg:.2f}° {asc_sign} (House 1)")

    print("\n--- PLANET POSITIONS ---")
    print(f"{'Planet':10s} {'Degree':>8s} {'Sign':>12s} {'House':>6s} {'Retro':>6s}")
    print("-"*45)
    for pname in PLANET_NAMES:
        pdata = planet_data[pname]
        retro = "Yes" if pdata["retrograde"] else "No"
        print(f"{pname:10s} {pdata['degree']:8.2f}° {pdata['sign']:>12s} {pdata['house']:6d} {retro:>6s}")

    print("\n--- DIGNITY, NAVAMSA (D9), DASHAMSA (D10) & FUNCTIONAL NATURE ---")
    print(f"{'Planet':10s} {'Dignity':>20s} {'D9 Sign':>12s} {'D10 Sign':>12s} {'Nature':>12s}")
    print("-"*72)
    for pname in CLASSICAL_7:
        dign = ", ".join(dignity_map[pname]) if dignity_map[pname] else "neutral"
        print(f"{pname:10s} {dign:>20s} {navamsa_map[pname]:>12s} {d10_map[pname]:>12s} {planet_nature_map[pname]:>12s}")
    print(f"\nAtmakaraka (soul indicator): {atmakaraka}")
    print(f"Amatyakaraka (career indicator): {amatyakaraka}")
    print(f"Navamsa Ascendant: {navamsa_asc}")
    print(f"Dashamsa Ascendant: {d10_asc}")

    print("\n--- HOUSE LORDS ---")
    for h in range(1, 13):
        lord = house_lords[h] if house_lords[h] else "None"
        print(f"House {h:2d}: {lord}")

    print(f"\n--- MOON NAKSHATRA ---")
    print(f"Nakshatra: {nakshatra} (Lord: {nakshatra_lord})")
    print(f"Pada: {pada}")

    print(f"\n--- VIMSHOTTARI DASHA ---")
    print(f"Starting Dasha at Birth: {start_lord} ({start_balance:.2f} years remaining)")
    print(f"Current Dasha: {current_maha} Mahadasha / {current_antar} Antardasha")

    print("\n--- TRANSITS (CURRENT PLANET POSITIONS) ---")
    print(f"{'Planet':10s} {'Degree':>8s} {'Sign':>12s}")
    print("-"*35)
    for pname in PLANET_NAMES:
        if pname in current_positions:
            cdata = current_positions[pname]
            print(f"{pname:10s} {cdata['degree']:8.2f}° {cdata['sign']:>12s}")

    print("\n--- ASPECT MAP (Who aspects whom) ---")
    for pname, aspects in aspect_map.items():
        if aspects:
            print(f"{pname:10s} ← aspected by: {', '.join(aspects)}")

def display_section(title, items):
    print("\n" + "="*70)
    print(title)
    print("="*70)
    if items:
        for item in items:
            print(f"• {item}")
    else:
        print("No specific information for this area.")

def display_all():
    print("\n" + "="*70)
    print("🔮 YOUR FULL READING")
    print("="*70)
    
    report = generate_plain_english()
    display_section("💪 HEALTH & BODY", report["health"])
    display_section("💰 WEALTH & FINANCES", report["wealth"])
    display_section("❤️ RELATIONSHIPS & MARRIAGE", report["relationships"])
    display_section("👶 CHILDREN & CREATIVITY", report["children"])
    display_section("💼 CAREER & LIFE PATH", report["career"])
    display_section("⏳ TIMING (What's happening now and next)", report["timing"])
    display_section("✨ STRENGTHS", report["strengths"])
    display_section("⚠️ GROWTH AREAS", report["weaknesses"])
    display_section("🌀 SPECIAL PATTERNS IN YOUR CHART", report["yogas"])
    display_section("🍀 YOUR LUCKY & CHALLENGING PLANETS", report["planet_nature"])
    
    print("\n" + "="*70)
    print("🌍 RIGHT NOW: TODAY'S PLANETARY WEATHER")
    print("="*70)
    print(f"As of today ({current_date.strftime('%B %d, %Y')}), here's what's active for each life area:")
    print()
    
    transit_areas = {
        1: "your personal identity and self-image",
        2: "your money, values, and what you own",
        3: "your communication, siblings, and short travels",
        4: "your home, family, and emotional foundation",
        5: "your creativity, children, and romantic expression",
        6: "your health, daily work, and service to others",
        7: "your relationships, partnerships, and open enemies",
        8: "your shared resources, transformation, and hidden matters",
        9: "your education, travel, and spiritual beliefs",
        10: "your career, reputation, and public image",
        11: "your friendships, goals, and social networks",
        12: "your spirituality, solitude, and hidden obstacles"
    }
    
    transit_types = {
        "Sun": ("The Sun's influence is lighting up ", "shifts every ~1 month"),
        "Moon": ("The Moon's influence is making you emotionally sensitive about ", "shifts every ~2-3 days"),
        "Mercury": ("Mercury's influence is making you think and communicate about ", "shifts every ~3-4 weeks"),
        "Venus": ("Venus's influence is bringing attraction, beauty, or money to ", "shifts every ~1 month"),
        "Mars": ("Mars's influence is bringing energy, action, or conflict to ", "shifts every ~6-7 weeks"),
        "Jupiter": ("Jupiter's influence is bringing expansion, luck, or overconfidence to ", "a slow, ~1-year theme"),
        "Saturn": ("Saturn's influence is bringing discipline, delay, or long-term building to ", "a slow, ~2.5-year theme"),
        "Rahu": ("Rahu's influence is bringing obsession, ambition, or illusion to ", "a slow, ~1.5-year theme"),
        "Ketu": ("Ketu's influence is bringing detachment, endings, or spiritual focus to ", "a slow, ~1.5-year theme")
    }
    
    print("Rahu and Ketu aren't physical planets — they're the two points where the Moon's path crosses the Sun's path in the sky (that's where eclipses happen). Vedic astrology treats them as full planets anyway: Rahu for chasing/craving/ambition, Ketu for release/detachment/spirituality.")
    print()
    
    if "Sun" in current_positions and "Mercury" in current_positions:
        sun_house = (current_positions["Sun"]["sign_idx"] - asc_idx) % 12 + 1
        merc_house = (current_positions["Mercury"]["sign_idx"] - asc_idx) % 12 + 1
        if sun_house == merc_house:
            print("(Quick note: Mercury never strays far from the Sun in the sky, so they often light up the same life area at the same time — that's not a glitch, it's normal.)")
            print()
    
    for pname in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu"]:
        if pname in current_positions and pname in planet_data:
            transit_house = (current_positions[pname]["sign_idx"] - asc_idx) % 12 + 1
            area = transit_areas.get(transit_house, "an area of your life")
            lead_text, speed_note = transit_types.get(pname, ("The current influence is on ", ""))
            print(f"• {lead_text}{area} ({speed_note}).")
    
    print("\n" + "="*70)
    print("END OF REPORT")
    print("="*70)

def display_health():
    report = generate_plain_english()
    display_section("💪 HEALTH & BODY", report["health"])

def display_wealth():
    report = generate_plain_english()
    display_section("💰 WEALTH & FINANCES", report["wealth"])

def display_relationships():
    report = generate_plain_english()
    display_section("❤️ RELATIONSHIPS & MARRIAGE", report["relationships"])

def display_children():
    report = generate_plain_english()
    display_section("👶 CHILDREN & CREATIVITY", report["children"])

def display_career():
    report = generate_plain_english()
    display_section("💼 CAREER & LIFE PATH", report["career"])

def display_timing():
    report = generate_plain_english()
    display_section("⏳ TIMING (What's happening now and next)", report["timing"])

def display_strengths():
    report = generate_plain_english()
    display_section("✨ STRENGTHS", report["strengths"])
    display_section("⚠️ GROWTH AREAS", report["weaknesses"])

def display_yogas():
    report = generate_plain_english()
    display_section("🌀 SPECIAL PATTERNS IN YOUR CHART", report["yogas"])

def display_planet_nature():
    report = generate_plain_english()
    display_section("🍀 YOUR LUCKY & CHALLENGING PLANETS", report["planet_nature"])

def display_transits():
    print("\n" + "="*70)
    print("🌍 TODAY'S PLANETARY WEATHER")
    print("="*70)
    print(f"As of today ({current_date.strftime('%B %d, %Y')}), here's what's active for each life area:")
    print()

    transit_areas = {
        1: "your personal identity and self-image",
        2: "your money, values, and what you own",
        3: "your communication, siblings, and short travels",
        4: "your home, family, and emotional foundation",
        5: "your creativity, children, and romantic expression",
        6: "your health, daily work, and service to others",
        7: "your relationships, partnerships, and open enemies",
        8: "your shared resources, transformation, and hidden matters",
        9: "your education, travel, and spiritual beliefs",
        10: "your career, reputation, and public image",
        11: "your friendships, goals, and social networks",
        12: "your spirituality, solitude, and hidden obstacles"
    }

    transit_types = {
        "Sun": ("The Sun's influence is lighting up ", "shifts every ~1 month"),
        "Moon": ("The Moon's influence is making you emotionally sensitive about ", "shifts every ~2-3 days"),
        "Mercury": ("Mercury's influence is making you think and communicate about ", "shifts every ~3-4 weeks"),
        "Venus": ("Venus's influence is bringing attraction, beauty, or money to ", "shifts every ~1 month"),
        "Mars": ("Mars's influence is bringing energy, action, or conflict to ", "shifts every ~6-7 weeks"),
        "Jupiter": ("Jupiter's influence is bringing expansion, luck, or overconfidence to ", "a slow, ~1-year theme"),
        "Saturn": ("Saturn's influence is bringing discipline, delay, or long-term building to ", "a slow, ~2.5-year theme"),
        "Rahu": ("Rahu's influence is bringing obsession, ambition, or illusion to ", "a slow, ~1.5-year theme"),
        "Ketu": ("Ketu's influence is bringing detachment, endings, or spiritual focus to ", "a slow, ~1.5-year theme")
    }

    print("Rahu and Ketu aren't physical planets — they're the two points where the Moon's path crosses the Sun's path in the sky (that's where eclipses happen). Vedic astrology treats them as full planets anyway: Rahu for chasing/craving/ambition, Ketu for release/detachment/spirituality.")
    print()

    if "Sun" in current_positions and "Mercury" in current_positions:
        sun_house = (current_positions["Sun"]["sign_idx"] - asc_idx) % 12 + 1
        merc_house = (current_positions["Mercury"]["sign_idx"] - asc_idx) % 12 + 1
        if sun_house == merc_house:
            print("(Quick note: Mercury never strays far from the Sun in the sky, so they often light up the same life area at the same time — that's not a glitch, it's normal.)")
            print()

    for pname in ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu"]:
        if pname in current_positions and pname in planet_data:
            transit_house = (current_positions[pname]["sign_idx"] - asc_idx) % 12 + 1
            area = transit_areas.get(transit_house, "an area of your life")
            lead_text, speed_note = transit_types.get(pname, ("The current influence is on ", ""))
            print(f"• {lead_text}{area} ({speed_note}).")

# =======================================================================
# SECTION 6: INTERACTIVE MENU
# =======================================================================

def show_menu():
    print("\n" + "="*60)
    print("🔮 WHAT WOULD YOU LIKE TO SEE?")
    print("="*60)
    print("  1. 🔮 FULL READING — Everything, all sections")
    print("  2. 💪 HEALTH — What the chart says about your body")
    print("  3. 💰 WEALTH — What the chart says about money and finances")
    print("  4. ❤️ RELATIONSHIPS — Love, partnerships, and marriage")
    print("  5. 👶 CHILDREN — Creativity and family")
    print("  6. 💼 CAREER — Your work path")
    print("  7. ⏳ TIMING — What's happening now and coming up")
    print("  8. ✨ STRENGTHS & GROWTH AREAS — What the chart flags repeatedly, good and hard")
    print("  9. 🌍 TODAY — Today's planetary weather (plain English)")
    print(" 10. 🌀 SPECIAL PATTERNS — Notable combinations in your chart")
    print(" 11. 🍀 LUCKY & CHALLENGING PLANETS — Which planets tend to help or challenge you")
    print("  0. EXIT")
    print("="*60)
    
    while True:
        choice = input("\nEnter your choice (0-11): ").strip()
        
        if choice == "1":
            display_all()
        elif choice == "2":
            display_health()
        elif choice == "3":
            display_wealth()
        elif choice == "4":
            display_relationships()
        elif choice == "5":
            display_children()
        elif choice == "6":
            display_career()
        elif choice == "7":
            display_timing()
        elif choice == "8":
            display_strengths()
        elif choice == "9":
            display_transits()
        elif choice == "10":
            display_yogas()
        elif choice == "11":
            display_planet_nature()
        elif choice == "0":
            print("Goodbye!")
            return False
        else:
            print("Invalid choice. Enter a number from 0-11.")
            continue
        
        print("\n")
        again = input("Press Enter to return to menu, or type 'q' to quit: ").strip()
        if again.lower() == 'q':
            print("Goodbye!")
            return False
    
    return True

# =======================================================================
# SECTION 7: RUN THE PROGRAM
# =======================================================================

if __name__ == "__main__":
    while True:
        if not show_menu():
            break