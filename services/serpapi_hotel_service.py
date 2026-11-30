"""
SerpAPI Hotel Search and Comparison Service for Tevelo.
Queries SerpAPI's Google Hotels engine for real-time hotel inventories,
amenities, guest review ratings, and nightly tariffs.
Uses LLM intelligence to evaluate candidates against the traveler's budget
and accommodation style, returning ONLY the single best-matching hotel.
"""
import json
import urllib.request
import urllib.parse
from datetime import datetime, date
from typing import Dict, Any, List, Optional

import config


def is_serpapi_configured() -> bool:
    """Returns True if SERPAPI_API_KEY is configured."""
    return bool(config.SERPAPI_API_KEY and config.SERPAPI_API_KEY.strip())


def clean_destination_query(destination: str) -> str:
    """Extracts a clean city/region search query from destination strings."""
    if not destination:
        return "Guwahati"
    cleaned = destination.strip()
    # Remove state or country parentheses, e.g. "Kaziranga National Park (Assam)" -> "Kaziranga National Park"
    import re
    cleaned = re.sub(r"\(.*?\)", "", cleaned).strip()
    return cleaned


def fetch_serpapi_hotels(
    destination: str,
    check_in_date: str,
    check_out_date: str,
    adults: int = 1,
    hotel_class_pref: str = "Any / Recommended",
    currency: str = "INR",
) -> Dict[str, Any]:
    """
    Queries SerpAPI's Google Hotels engine for available hotel properties.
    """
    if not is_serpapi_configured():
        return {
            "success": False,
            "error": "SERPAPI_API_KEY is not configured in .env. Please provide a valid SerpAPI key.",
        }

    query_dest = clean_destination_query(destination)
    search_q = f"hotels in {query_dest}"

    params = {
        "engine": "google_hotels",
        "q": search_q,
        "check_in_date": check_in_date,
        "check_out_date": check_out_date,
        "adults": str(max(1, adults)),
        "currency": currency,
        "hl": "en",
        "api_key": config.SERPAPI_API_KEY.strip(),
    }

    url = "https://serpapi.com/search.json?" + urllib.parse.urlencode(params)

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Tevelo-Travel-App/2.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))

            properties_raw = data.get("properties", [])
            google_hotels_url = data.get("search_metadata", {}).get(
                "google_hotels_url",
                f"https://www.google.com/travel/search?q={urllib.parse.quote(search_q)}"
            )

            if not properties_raw:
                return {
                    "success": False,
                    "error": f"No hotel properties returned by SerpAPI for '{search_q}' ({check_in_date} to {check_out_date}).",
                    "google_hotels_url": google_hotels_url,
                }

            parsed_candidates = []
            for prop in properties_raw[:15]:  # Analyze top 15 candidate properties
                name = prop.get("name", "Hotel Property")
                hotel_class = prop.get("hotel_class", "Standard Hotel")
                rating = prop.get("overall_rating", 0.0)
                reviews = prop.get("reviews", 0)
                amenities = prop.get("amenities", [])
                link = prop.get("link") or google_hotels_url

                # Image thumbnail
                images = prop.get("images", [])
                thumbnail = images[0].get("thumbnail", "") if images else ""

                # Pricing
                rate_night_obj = prop.get("rate_per_night", {})
                rate_night_str = rate_night_obj.get("display_price") or rate_night_obj.get("lowest", "")
                rate_night_raw = rate_night_obj.get("extracted_display_price") or rate_night_obj.get("extracted_lowest", 0)

                total_rate_obj = prop.get("total_rate", {})
                total_rate_str = total_rate_obj.get("display_price") or total_rate_obj.get("lowest", "")
                total_rate_raw = total_rate_obj.get("extracted_display_price") or total_rate_obj.get("extracted_lowest", 0)

                if not rate_night_str and rate_night_raw:
                    rate_night_str = f"₹{rate_night_raw:,.0f}" if currency == "INR" else f"${rate_night_raw:,.0f}"

                if not total_rate_str and total_rate_raw:
                    total_rate_str = f"₹{total_rate_raw:,.0f}" if currency == "INR" else f"${total_rate_raw:,.0f}"

                desc = prop.get("description", "")

                parsed_candidates.append({
                    "name": name,
                    "hotel_class": hotel_class,
                    "rating": float(rating) if rating else 4.0,
                    "reviews_count": int(reviews) if reviews else 0,
                    "rate_per_night_str": rate_night_str or "Rates upon request",
                    "rate_per_night_raw": rate_night_raw or 999999,
                    "total_rate_str": total_rate_str or rate_night_str or "Tariff upon request",
                    "total_rate_raw": total_rate_raw or rate_night_raw or 999999,
                    "amenities": amenities[:6] if amenities else ["Wi-Fi", "Room Service"],
                    "thumbnail": thumbnail,
                    "link": link,
                    "description": desc,
                    "currency": currency,
                })

            return {
                "success": True,
                "candidates": parsed_candidates,
                "google_hotels_url": google_hotels_url,
                "total_found": len(properties_raw),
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
            "error": f"Failed to retrieve hotel data from SerpAPI: {str(e)}",
        }


def compare_and_select_best_hotel(
    candidates: List[Dict[str, Any]],
    destination: str,
    check_in_date: str,
    check_out_date: str,
    user_query: str = "",
    budget: str = "",
    travel_style: str = "",
    google_hotels_url: str = "",
) -> Dict[str, Any]:
    """
    Compares candidate hotels and uses LLM intelligence to select and return
    ONLY the single best-matching hotel with full justification.
    """
    if not candidates:
        return {
            "success": False,
            "error": "No hotel candidates available to evaluate.",
        }

    # Sort candidates by rating and review count as baseline
    sorted_candidates = sorted(
        candidates,
        key=lambda h: (h["rating"] >= 4.0, h["rating"], -h["rate_per_night_raw"]),
        reverse=True
    )
    baseline_top = sorted_candidates[0]

    # Calculate nights
    try:
        d1 = datetime.strptime(check_in_date, "%Y-%m-%d").date()
        d2 = datetime.strptime(check_out_date, "%Y-%m-%d").date()
        nights = max(1, (d2 - d1).days)
    except Exception:
        nights = 2

    # LLM comparative evaluation
    try:
        llm = config.get_llm()
        candidates_summary = []
        for i, h in enumerate(sorted_candidates[:8]):
            amenities_txt = ", ".join(h["amenities"])
            candidates_summary.append(
                f"Option {i+1}: {h['name']} ({h['hotel_class']}) | Rating: {h['rating']} ({h['reviews_count']} reviews) | "
                f"Nightly Rate: {h['rate_per_night_str']} | Total Stay: {h['total_rate_str']} | Amenities: {amenities_txt}"
            )

        prompt = f"""You are Tevelo's Hospitality and Hotel Selection Specialist.
Evaluate the following hotel options retrieved live from SerpAPI Google Hotels:

USER CONTEXT:
- Destination: {destination}
- Dates: {check_in_date} to {check_out_date} ({nights} nights)
- Budget Context: {budget}
- Travel / Accommodation Style: {travel_style or 'Comfortable 3-4 star accommodation'}
- User Trip Request: {user_query}

RETRIEVED HOTEL OPTIONS:
{chr(10).join(candidates_summary)}

TASK:
1. Select the SINGLE BEST hotel option for the user, balancing:
   - Guest satisfaction and verified ratings (prefer 4.2+ ratings)
   - Value for money and alignment with user's travel style and budget
   - Essential amenities (e.g. Free Wi-Fi, Breakfast, Pool, Location comfort)
2. Write a clear, 2-3 sentence justification explaining why this specific hotel is the best choice over the others.
3. Return your response in STRICT JSON format:
{{
  "selected_option_index": 1,
  "explanation": "Why this hotel was selected..."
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
            explanation = decision.get(
                "explanation",
                f"Selected {best['name']} as the top accommodation offering high guest satisfaction ({best['rating']} ⭐) and excellent amenities ({', '.join(best['amenities'][:3])})."
            )
        else:
            best = baseline_top
            explanation = f"Selected {best['name']} ({best['hotel_class']}) as the best value stay with a {best['rating']} ⭐ rating and competitive tariff of {best['rate_per_night_str']}/night."

    except Exception as e:
        print(f"[SerpAPI Hotel Comparison LLM Notice]: {e}")
        best = baseline_top
        explanation = f"Selected {best['name']} ({best['hotel_class']}) based on exceptional guest ratings ({best['rating']} ⭐ from {best['reviews_count']} reviews) and prime amenities ({', '.join(best['amenities'][:3])})."

    return {
        "success": True,
        "best_hotel": {
            "hotel_name": best["name"],
            "hotel_class": best["hotel_class"],
            "rating": best["rating"],
            "reviews_count": best["reviews_count"],
            "rate_per_night": best["rate_per_night_str"],
            "total_rate": best["total_rate_str"],
            "amenities": best["amenities"],
            "thumbnail": best["thumbnail"],
            "destination": destination,
            "check_in": check_in_date,
            "check_out": check_out_date,
            "nights_count": nights,
            "explanation": explanation,
            "source_url": best["link"],
            "price_verification_status": "Advertised web rate via SerpAPI (Google Hotels) • Confirm live availability on provider site",
            "total_options_analyzed": len(candidates),
        }
    }
