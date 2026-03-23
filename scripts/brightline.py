#!/usr/bin/env python3
"""
Brightline Train Trip Search
Fetches trip info from Brightline's BFF API.

Usage:
    python3 brightline.py stations
    python3 brightline.py search <from> <to> <date> [--adults N] [--kids N]
    python3 brightline.py search WPT EKW 2026-02-04
    python3 brightline.py search "West Palm Beach" Miami tomorrow

Station codes:
    MCO/ORL - Orlando
    WPT/WPB - West Palm Beach
    RRN/BOC - Boca Raton
    FBT/FTL - Fort Lauderdale
    AVE     - Aventura
    EKW/MIA - Miami
"""

import sys
import json
import requests
from datetime import datetime, timedelta

BFF_URL = "https://bff.gobrightline.com"
AUTH_TOKEN = "aGhlOVIzd1lxRXh0a2pZTjB0NHM6ZlVPbE9HVVdoRzE4Uk51dTVob0Y="
STATIONS_URL = "https://www.gobrightline.com/rest/api.stations.en-us.xjson"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36",
    "Authorization": f"Basic {AUTH_TOKEN}",
    "Origin": "https://www.gobrightline.com",
    "Referer": "https://www.gobrightline.com/",
}

# Aliases for station codes
ALIASES = {
    "orlando": "MCO", "orl": "MCO", "mco": "MCO",
    "west palm beach": "WPT", "wpb": "WPT", "wpt": "WPT", "west palm": "WPT",
    "boca raton": "RRN", "boca": "RRN", "boc": "RRN", "rrn": "RRN",
    "fort lauderdale": "FBT", "ftl": "FBT", "fbt": "FBT", "lauderdale": "FBT",
    "aventura": "AVE", "ave": "AVE",
    "miami": "EKW", "mia": "EKW", "ekw": "EKW",
}


def resolve_station(name: str) -> str:
    """Resolve a station name/code to the Brightline station ID."""
    key = name.strip().lower()
    if key in ALIASES:
        return ALIASES[key]
    # Try uppercase as-is
    upper = name.strip().upper()
    if upper in ("MCO", "WPT", "RRN", "FBT", "AVE", "EKW"):
        return upper
    raise ValueError(f"Unknown station: {name}. Use: Orlando, West Palm Beach, Boca Raton, Fort Lauderdale, Aventura, Miami")


def resolve_date(date_str: str) -> str:
    """Resolve a date string to YYYY-MM-DD format."""
    lower = date_str.lower().strip()
    today = datetime.now()
    
    if lower == "today":
        return today.strftime("%Y-%m-%d")
    elif lower == "tomorrow":
        return (today + timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Day of week
    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    if lower in days:
        target = days.index(lower)
        current = today.weekday()
        delta = (target - current) % 7
        if delta == 0:
            delta = 7
        return (today + timedelta(days=delta)).strftime("%Y-%m-%d")
    
    # Try parsing
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y", "%m/%d"):
        try:
            d = datetime.strptime(date_str, fmt)
            if d.year < 2000:
                d = d.replace(year=today.year)
            return d.strftime("%Y-%m-%d")
        except ValueError:
            continue
    
    return date_str  # Return as-is, let API validate


def get_stations():
    """Fetch all Brightline stations."""
    resp = requests.get(STATIONS_URL, headers={"User-Agent": HEADERS["User-Agent"]}, timeout=10)
    resp.raise_for_status()
    return resp.json()


def search_journeys(origin: str, destination: str, date: str, adults: int = 1, kids: int = 0, infants: int = 0):
    """Search for Brightline train journeys."""
    origin_id = resolve_station(origin)
    dest_id = resolve_station(destination)
    travel_date = resolve_date(date)
    
    params = {
        "originID": origin_id,
        "destinationID": dest_id,
        "travelDate": f"{travel_date}T00:00:00.000Z",
        "adults": adults,
        "children": kids,
        "infants": infants,
    }
    
    resp = requests.get(
        f"{BFF_URL}/en/public/booking/journeys",
        params=params,
        headers=HEADERS,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    
    # Parse and simplify
    journeys = data.get("journeys", [])
    results = []
    
    for j in journeys:
        dep_utc = j.get("departureTime", "")
        arr_utc = j.get("arrivalTime", "")
        
        # Parse times and convert to ET
        dep_dt = datetime.fromisoformat(dep_utc.replace("Z", "+00:00"))
        arr_dt = datetime.fromisoformat(arr_utc.replace("Z", "+00:00"))
        
        # ET = UTC - 5
        dep_et = dep_dt - timedelta(hours=5)
        arr_et = arr_dt - timedelta(hours=5)
        
        products = {}
        for p in j.get("seatProducts", []):
            products[p["seatingClassType"]] = {
                "name": p.get("name", ""),
                "price": p.get("displayedPrice"),
                "original_price": p.get("displayedOriginalPrice"),
                "code": p.get("productCode", ""),
            }
        
        results.append({
            "train": j.get("name", ""),
            "departure": dep_et.strftime("%I:%M %p"),
            "arrival": arr_et.strftime("%I:%M %p"),
            "departure_utc": dep_utc,
            "arrival_utc": arr_utc,
            "duration_min": j.get("duration"),
            "stops": j.get("numberOfStops", 0),
            "origin": j.get("origin", {}).get("name", ""),
            "destination": j.get("destination", {}).get("name", ""),
            "available": j.get("isAvailable", False),
            "fares": products,
        })
    
    return {
        "query": {
            "from": origin_id,
            "to": dest_id,
            "date": travel_date,
            "adults": adults,
            "kids": kids,
        },
        "count": len(results),
        "journeys": results,
    }


def format_results(data: dict) -> str:
    """Format search results for human reading."""
    q = data["query"]
    lines = [f"🚄 Brightline: {q['from']} → {q['to']} on {q['date']} ({data['count']} trains)\n"]
    
    for j in data["journeys"]:
        status = "✅" if j["available"] else "❌"
        stops = "Direct" if j["stops"] == 0 else f"{j['stops']} stop(s)"
        duration = f"{j['duration_min']}min"
        
        smart = j["fares"].get("smart", {})
        premium = j["fares"].get("premium", {})
        
        smart_price = f"${smart['price']}" if smart.get("price") is not None else "N/A"
        prem_price = f"${premium['price']}" if premium.get("price") is not None else "N/A"
        
        lines.append(
            f"  {status} Train #{j['train']}  {j['departure']} → {j['arrival']}  "
            f"({duration}, {stops})  Smart: {smart_price}  Premium: {prem_price}"
        )
    
    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    cmd = sys.argv[1].lower()
    
    if cmd == "stations":
        data = get_stations()
        print(json.dumps(data, indent=2))
    
    elif cmd == "search":
        if len(sys.argv) < 5:
            print("Usage: brightline.py search <from> <to> <date> [--adults N] [--kids N]")
            sys.exit(1)
        
        origin = sys.argv[2]
        dest = sys.argv[3]
        date = sys.argv[4]
        
        adults = 1
        kids = 0
        
        # Parse optional args
        i = 5
        while i < len(sys.argv):
            if sys.argv[i] == "--adults" and i + 1 < len(sys.argv):
                adults = int(sys.argv[i + 1])
                i += 2
            elif sys.argv[i] == "--kids" and i + 1 < len(sys.argv):
                kids = int(sys.argv[i + 1])
                i += 2
            else:
                i += 1
        
        data = search_journeys(origin, dest, date, adults=adults, kids=kids)
        
        # Print both human-readable and JSON
        if sys.stdout.isatty():
            print(format_results(data))
        else:
            print(json.dumps(data, indent=2))
    
    elif cmd == "search-json":
        if len(sys.argv) < 5:
            print("Usage: brightline.py search-json <from> <to> <date>")
            sys.exit(1)
        data = search_journeys(sys.argv[2], sys.argv[3], sys.argv[4])
        print(json.dumps(data, indent=2))
    
    else:
        print(f"Unknown command: {cmd}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
