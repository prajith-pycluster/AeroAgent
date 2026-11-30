"""
SerpAPI Flight Search and Comparison Service for Tevelo.
Integrates SerpAPI's Google Flights and multi-source flight search engine
to query real airline inventories, compare multiple available options,
and use LLM intelligence to evaluate and return ONLY the single best-matching flight.
"""
import json
import urllib.request
import urllib.parse
from datetime import datetime, date
from typing import Dict, Any, List, Optional

import config

# Mapping for standard cabin classes in SerpAPI google_flights
CABIN_CLASS_MAP = {
    "economy": "1",
    "premium economy": "2",
    "business": "3",
    "first class": "4",
}

# Common airport mapping helper
AIRPORT_IATA_MAP = {
    # India Hubs & Cities
    "bengaluru": "BLR",
    "bangalore": "BLR",
    "pune": "PNQ",
    "mumbai": "BOM",
    "delhi": "DEL",
    "new delhi": "DEL",
    "chennai": "MAA",
    "hyderabad": "HYD",
    "kolkata": "CCU",
    "guwahati": "GAU",
    "kaziranga": "GAU",
    "srinagar": "SXR",
    "goa": "GOI",
    "dabolim": "GOI",
    "mopa": "GOX",
    "jaipur": "JAI",
    "ahmedabad": "AMD",
    "kochi": "COK",
    "cochin": "COK",
    "thiruvananthapuram": "TRV",
    "trivandrum": "TRV",
    "kozhikode": "CCJ",
    "calicut": "CCJ",
    "varanasi": "VNS",
    "amritsar": "ATQ",
    "chandigarh": "IXC",
    "lucknow": "LKO",
    "patna": "PAT",
    "bhubaneswar": "BBI",
    "ranchi": "IXR",
    "indore": "IDR",
    "bhopal": "BHO",
    "nagpur": "NAG",
    "visakhapatnam": "VTZ",
    "vizag": "VTZ",
    "vijayawada": "VGA",
    "mangalore": "IXE",
    "coimbatore": "CJB",
    "madurai": "IXM",
    "tiruchirappalli": "TRZ",
    "trichy": "TRZ",
    "bagdogra": "IXB",
    "darjeeling": "IXB",
    "gangtok": "IXB",
    "leh": "IXL",
    "ladakh": "IXL",
    "dehradun": "DED",
    "udaipur": "UDR",
    "jodhpur": "JDH",
    "port blair": "IXZ",
    "andaman": "IXZ",
    "shillong": "SHL",
    "surat": "STV",
    "vadodara": "BDQ",
    "rajkot": "RAJ",
    # International Hubs
    "london": "LHR",
    "heathrow": "LHR",
    "gatwick": "LGW",
    "new york": "JFK",
    "jfk": "JFK",
    "newark": "EWR",
    "dubai": "DXB",
    "abu dhabi": "AUH",
    "doha": "DOH",
    "singapore": "SIN",
    "bangkok": "BKK",
    "phuket": "HKT",
    "kuala lumpur": "KUL",
    "bali": "DPS",
    "denpasar": "DPS",
    "hanoi": "HAN",
    "paris": "CDG",
    "tokyo": "HND",
    "narita": "NRT",
    "frankfurt": "FRA",
    "amsterdam": "AMS",
    "zurich": "ZRH",
    "istanbul": "IST",
    "sydney": "SYD",
    "melbourne": "MEL",
    "toronto": "YYZ",
    "los angeles": "LAX",
    "san francisco": "SFO",
    "chicago": "ORD",
    "kathmandu": "KTM",
    "colombo": "CMB",
    "male": "MLE",
    "maldives": "MLE",
}


def is_serpapi_configured() -> bool:
    """Returns True if SERPAPI_API_KEY is configured."""
    return bool(config.SERPAPI_API_KEY and config.SERPAPI_API_KEY.strip())


def resolve_iata_code(location_str: str, default_fallback: str = "") -> str:
    """Extracts or resolves a 3-letter IATA code from user city/airport text."""
    if not location_str:
        return default_fallback

    import re
    # 1. Check if there is an explicit IATA code in parentheses like "Bengaluru (BLR)" or "Pune (PNQ)"
    paren_match = re.search(r"\(([A-Za-z]{3})\)", location_str)
    if paren_match:
        return paren_match.group(1).upper()

    # 2. Check dictionary for city/region name matches
    low = location_str.strip().lower()
    for name, code in AIRPORT_IATA_MAP.items():
        if name in low:
            return code

    # 3. Fallback: if user typed a clean 3-letter code like "PNQ", "SXR", "JFK"
    cleaned = location_str.strip().upper()
    if len(cleaned) == 3 and cleaned.isalpha() and cleaned not in ("THE", "AND", "FOR", "NEW", "SAN", "AIR", "OUT", "WAY"):
        return cleaned

    return default_fallback


def format_duration_mins(minutes: Optional[int]) -> str:
    """Converts total duration minutes to 'Xh Ym'."""
    if not minutes:
        return "N/A"
    hrs = minutes // 60
    rem_mins = minutes % 60
    if hrs > 0 and rem_mins > 0:
        return f"{hrs}h {rem_mins}m"
    elif hrs > 0:
        return f"{hrs}h"
    else:
        return f"{rem_mins}m"


def fetch_serpapi_flights(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: Optional[str] = None,
    passengers: int = 1,
    cabin_class: str = "Economy",
    currency: str = "INR",
) -> Dict[str, Any]:
    """
    Queries SerpAPI Google Flights engine for available flight options.
    """
    if not is_serpapi_configured():
        return {
            "success": False,
            "error": "SERPAPI_API_KEY is not configured in .env. Please provide a valid SerpAPI key.",
        }

    orig_iata = resolve_iata_code(origin, default_fallback="BLR")
    dest_iata = resolve_iata_code(destination, default_fallback="")

    if not dest_iata:
        return {
            "success": False,
            "error": f"Could not determine airport for destination '{destination}'. Please enter an airport IATA code (e.g. PNQ, DEL, BOM, SXR, GAU) or city name.",
        }

    if orig_iata == dest_iata:
        return {
            "success": False,
            "error": f"Origin and destination cannot both be '{orig_iata}'. Please enter a different destination city or airport code.",
        }

    cabin_code = CABIN_CLASS_MAP.get(cabin_class.strip().lower(), "1")
    trip_type = "1" if return_date else "2"  # 1: Round-trip, 2: One-way

    params = {
        "engine": "google_flights",
        "departure_id": orig_iata,
        "arrival_id": dest_iata,
        "outbound_date": departure_date,
        "type": trip_type,
        "currency": currency,
        "adults": str(max(1, passengers)),
        "travel_class": cabin_code,
        "hl": "en",
        "api_key": config.SERPAPI_API_KEY.strip(),
    }

    if return_date:
        params["return_date"] = return_date

    url = "https://serpapi.com/search.json?" + urllib.parse.urlencode(params)

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Tevelo-Travel-App/2.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))

            best_flights_raw = data.get("best_flights", [])
            other_flights_raw = data.get("other_flights", [])
            all_raw = best_flights_raw + other_flights_raw
            google_flights_url = data.get("search_metadata", {}).get("google_flights_url", "https://www.google.com/travel/flights")

            if not all_raw:
                return {
                    "success": False,
                    "error": f"No flights returned by SerpAPI for {orig_iata} ➔ {dest_iata} on {departure_date}.",
                    "google_flights_url": google_flights_url,
                }

            parsed_candidates = []
            for item in all_raw[:12]:  # Take top 12 options for evaluation
                flights_list = item.get("flights", [])
                if not flights_list:
                    continue

                first_fl = flights_list[0]
                last_fl = flights_list[-1]
                airline_name = first_fl.get("airline", "Airline")
                flight_no = first_fl.get("flight_number", "")
                airline_logo = item.get("airline_logo") or first_fl.get("airline_logo", "")

                dep_apt = first_fl.get("departure_airport", {})
                arr_apt = last_fl.get("arrival_airport", {})

                dep_time = dep_apt.get("time", "")
                arr_time = arr_apt.get("time", "")

                total_mins = item.get("total_duration", 0)
                dur_str = format_duration_mins(total_mins)

                layovers = item.get("layovers", [])
                stops_count = len(layovers)
                if stops_count == 0:
                    stops_desc = "Non-stop (Direct)"
                else:
                    stop_names = [f"{l.get('name', 'Layover')} ({l.get('id', '')})" for l in layovers]
                    stops_desc = f"{stops_count} Stop ({', '.join(stop_names)})"

                price_val = item.get("price")
                formatted_price = f"₹{price_val:,.0f}" if (price_val and currency == "INR") else f"${price_val}" if price_val else "Fare upon request"

                extensions = first_fl.get("extensions", [])

                parsed_candidates.append({
                    "airline": airline_name,
                    "airline_logo": airline_logo,
                    "flight_number": flight_no,
                    "origin_code": dep_apt.get("id", orig_iata),
                    "origin_name": dep_apt.get("name", origin),
                    "destination_code": arr_apt.get("id", dest_iata),
                    "destination_name": arr_apt.get("name", destination),
                    "departure_time": dep_time,
                    "arrival_time": arr_time,
                    "duration": dur_str,
                    "duration_mins": total_mins,
                    "stops": stops_desc,
                    "stops_count": stops_count,
                    "price_raw": price_val or 999999,
                    "price_formatted": formatted_price,
                    "currency": currency,
                    "amenities": ", ".join(extensions) if extensions else "Standard amenities",
                    "carbon_emissions": item.get("carbon_emissions", {}).get("this_flight", "Standard"),
                })

            return {
                "success": True,
                "candidates": parsed_candidates,
                "google_flights_url": google_flights_url,
                "total_found": len(all_raw),
            }

    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8")
        return {
            "success": False,
            "error": f"SerpAPI Error ({e.code}): {err_msg}",
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to retrieve flight data from SerpAPI: {str(e)}",
        }


def compare_and_select_best_flight(
    candidates: List[Dict[str, Any]],
    user_query: str = "",
    budget: str = "",
    preferences: str = "",
    google_flights_url: str = "",
) -> Dict[str, Any]:
    """
    Compares the retrieved flight candidates and uses LLM intelligence to select
    and return ONLY the single best-matching flight with full justification.
    """
    if not candidates:
        return {
            "success": False,
            "error": "No flight candidates available to evaluate.",
        }

    # Sort candidates by price and stops as baseline
    sorted_candidates = sorted(candidates, key=lambda c: (c["stops_count"], c["price_raw"], c["duration_mins"]))
    baseline_top = sorted_candidates[0]

    # Use LLM to perform deep comparative analysis
    try:
        llm = config.get_llm()
        candidates_summary = []
        for i, c in enumerate(sorted_candidates[:6]):
            candidates_summary.append(
                f"Option {i+1}: {c['airline']} ({c['flight_number']}) | Route: {c['origin_code']} -> {c['destination_code']} | "
                f"Departs: {c['departure_time']} Arrives: {c['arrival_time']} | Duration: {c['duration']} | "
                f"Stops: {c['stops']} | Price: {c['price_formatted']} | Amenities: {c['amenities']}"
            )

        prompt = f"""You are Tevelo's Flight Comparison Specialist.
Evaluate the following flight options retrieved from SerpAPI Google Flights:

USER CONTEXT:
- Trip Query / Destination: {user_query}
- Budget Context: {budget}
- Preferences: {preferences}

RETRIEVED FLIGHT OPTIONS:
{chr(10).join(candidates_summary)}

TASK:
1. Select the SINGLE BEST flight option for the user, balancing:
   - Price competitiveness
   - Non-stop or minimal layover duration
   - Convenient departure and arrival hours
   - Airline reliability
2. Write a clear, 2-3 sentence justification explaining why this specific flight is the best choice over the others.
3. Return your response in STRICT JSON format:
{{
  "selected_option_index": 1,
  "explanation": "Why this flight was selected..."
}}
"""
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)

        # Parse JSON
        import re
        json_match = re.search(r"\{.*\}", content, re.DOTALL)
        if json_match:
            decision = json.loads(json_match.group(0))
            idx = int(decision.get("selected_option_index", 1)) - 1
            if 0 <= idx < len(sorted_candidates):
                best = sorted_candidates[idx]
            else:
                best = baseline_top
            explanation = decision.get("explanation", f"Selected {best['airline']} as the most optimal balance of fare ({best['price_formatted']}) and duration ({best['duration']}).")
        else:
            best = baseline_top
            explanation = f"Selected {best['airline']} ({best['stops']}) as the best value flight option with a fare of {best['price_formatted']} and convenient travel duration of {best['duration']}."

    except Exception as e:
        print(f"[SerpAPI Comparison LLM Notice]: {e}")
        best = baseline_top
        explanation = f"Selected {best['airline']} ({best['stops']}) as the top-ranked flight based on fare efficiency ({best['price_formatted']}) and total travel time ({best['duration']})."

    return {
        "success": True,
        "best_flight": {
            "airline_name": best["airline"],
            "airline_logo": best["airline_logo"],
            "flight_number": best["flight_number"],
            "origin": f"{best['origin_name']} ({best['origin_code']})",
            "destination": f"{best['destination_name']} ({best['destination_code']})",
            "origin_code": best["origin_code"],
            "destination_code": best["destination_code"],
            "departure_time": best["departure_time"],
            "arrival_time": best["arrival_time"],
            "duration": best["duration"],
            "stops": best["stops"],
            "price": best["price_formatted"],
            "currency": best["currency"],
            "amenities": best["amenities"],
            "explanation": explanation,
            "source_url": google_flights_url,
            "price_verification_status": "Advertised web fare via SerpAPI (Google Flights) • Confirm live availability on provider site",
            "total_options_analyzed": len(candidates),
        }
    }
