"""
Parsing and metadata extraction logic for Tevelo travel dossiers.
Handles markdown sanitization, activity block deconstruction,
time-slot normalization, and robust metadata inference.
"""
import re

def _format_card_text(text: str) -> str:
    """Safely format markdown bold/italics to HTML tags for rendering inside HTML divs."""
    if not text:
        return ""
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)
    return s

def _clean_md(text: str) -> str:
    """
    Strip HTML tags (especially <br>) and normalize unicode characters
    (non-breaking spaces, narrow spaces, dashes, keycap emoji numbers) so Markdown and tables render natively.
    """
    if not text:
        return ""
    text = text.replace('\u202f', ' ').replace('\u00a0', ' ')
    text = text.replace('\u2011', '-').replace('\u2012', '-').replace('\u2013', '–').replace('\u2014', '—')
    for d in range(10):
        text = text.replace(f"{d}\ufe0f\u20e3", f"{d}. ").replace(f"{d}\u20e3", f"{d}. ")
    text = text.replace("🔟", "10. ")
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    return text.strip()



def split_title_desc(act_desc: str):
    """
    Separates the main activity title from its detailed description
    to prevent repetitive headings and cleanly organize card content.
    Works dynamically for any destination worldwide without hardcoded cities.
    """
    clean = re.sub(r'\*+', '', act_desc).strip()
    clean = re.sub(r'<[^>]+>', '', clean).strip()
    clean = re.sub(r'^[•\-\*]\s*', '', clean)
    clean = re.sub(r'^\d+[\.\)]\s*', '', clean).strip()

    # 1. Separators: colon, en-dash, em-dash, hyphen
    for sep in [": ", " – ", " — ", " - ", " : "]:
        if sep in clean:
            parts = clean.split(sep, 1)
            t = parts[0].strip()
            d = parts[1].strip()
            if 2 <= len(t) < 60 and len(d) > 0 and not t.endswith("."):
                return t, d

    # 2. Bracket format: "Shinjuku Gyoen (Tranquil traditional garden and greenhouses)"
    if "(" in clean and ")" in clean:
        parts = clean.split("(", 1)
        t = parts[0].strip()
        d = parts[1].rstrip(")").strip()
        if t and 2 <= len(t) < 60:
            return t, d

    # 3. Arrow format: "Airport ➔ Hotel Transfer"
    for arr in [" → ", " -> ", " ➔ "]:
        if arr in clean:
            parts = clean.split(arr, 1)
            return parts[0].strip() + " ➔ Transfer", clean

    # 4. First sentence format
    sentences = re.split(r'\.\s+', clean, maxsplit=1)
    if len(sentences) == 2 and 5 <= len(sentences[0]) < 60:
        return sentences[0].strip(), sentences[1].strip()

    return clean, ""


def resolve_contextual_suggestions(act_desc: str, time_slot: str, day_num: int, day_title: str, guides: dict = None) -> list[dict]:
    """
    Contextually assigns specific, non-repetitive travel intelligence suggestions
    (flight guidelines, stay criteria, safety advice, weather clothing tips, and budget savings)
    into the matching scheduled activity card for ANY destination.
    """
    clean_desc = re.sub(r'\*+', '', act_desc).lower()
    time_l = time_slot.lower()
    suggestions = []

    # 1. Flights
    if any(w in clean_desc for w in ["flight", "airline", "airport departure", "aviation", "touchdown", "terminal"]):
        if any(w in clean_desc for w in ["return", "departure back", "evening flight", "fly back", "depart"]):
            suggestions.append({
                "type": "✈️ Travel Guidance",
                "tag_class": "tip-flight",
                "text": "Direct return flight leg. Keep passport/photo ID and boarding pass accessible; allow 2.5 hours before departure for luggage check and security clearance."
            })
            suggestions.append({
                "type": "💰 Budget Tip",
                "tag_class": "tip-budget",
                "text": "Verify checked baggage allowance in advance to avoid last-minute terminal excess weight fees."
            })
        else:
            suggestions.append({
                "type": "✈️ Travel Guidance",
                "tag_class": "tip-flight",
                "text": "Outbound scheduled flight. Complete online web check-in 24 hours prior to departure to secure preferred window/aisle seating."
            })
            suggestions.append({
                "type": "💰 Budget Tip",
                "tag_class": "tip-budget",
                "text": "Advance flight booking 3–4 weeks prior consistently unlocks lower aviation fare tiers."
            })

    # 2. Airport Transfer
    elif any(w in clean_desc for w in ["airport → hotel", "airport -> hotel", "airport transfer", "airport to hotel"]):
        suggestions.append({
            "type": "🚕 Ground Transit",
            "tag_class": "tip-flight",
            "text": "Airport ground transportation (app rideshare, airport express train, or official prepaid taxi). Confirm pickup zone before exiting arrival terminal."
        })
        suggestions.append({
            "type": "💰 Budget Tip",
            "tag_class": "tip-budget",
            "text": "Prepaid airport transit booths or scheduled airport express rail avoid roadside surge pricing."
        })

    # 3. Hotel Check-in / Stays
    elif any(w in clean_desc for w in ["check-in", "check‑in", "hotel", "freshen up", "resort", "accommodation"]):
        suggestions.append({
            "type": "🏨 Stay Guidance",
            "tag_class": "tip-hotel",
            "text": "Vetted central accommodation. Request an upper-floor quiet room upon arrival and verify complimentary breakfast and check-out times."
        })
        suggestions.append({
            "type": "💰 Budget Tip",
            "tag_class": "tip-budget",
            "text": "Boutique properties and business hotels offer complimentary luggage storage if arriving prior to standard 14:00 check-in."
        })

    # 4. Dining / Street Food / Regional Meals
    elif any(w in clean_desc for w in ["food", "lunch", "dinner", "breakfast", "cafe", "café", "restaurant", "dining", "street food", "bakery", "thali", "brunch", "bhel"]):
        suggestions.append({
            "type": "🍽️ Dining Guidance",
            "tag_class": "tip-food",
            "text": "Sample authentic local culinary specialties and neighborhood eateries; carry local currency for street vendors."
        })
        suggestions.append({
            "type": "💡 Dining Tip",
            "tag_class": "tip-budget",
            "text": "Neighborhood lunch menus often offer the same chef specialties as dinner service at 30–40% lower tariffs."
        })

    # 5. Sightseeing / Temples / Museums / Monuments / Palaces / Forts
    elif any(w in clean_desc for w in ["temple", "museum", "palace", "fort", "shaniwar", "aga khan", "monument", "historic", "heritage", "shrine"]):
        suggestions.append({
            "type": "🏛️ Heritage Guidance",
            "tag_class": "tip-general",
            "text": "Verify current visitor hours, check for online fast-track tickets, and adhere to local cultural attire and photography regulations."
        })
        suggestions.append({
            "type": "💡 Visitor Tip",
            "tag_class": "tip-budget",
            "text": "Many state museums and heritage monuments offer combined visitor circuit passes or free entry on designated cultural days."
        })

    # 6. Outdoor / Trek / Walking / Parks
    elif any(w in clean_desc for w in ["trek", "hike", "walk", "climb", "outdoor", "park", "garden", "summit", "sinhagad", "beach"]):
        suggestions.append({
            "type": "👟 Safety & Gear",
            "tag_class": "tip-safety",
            "text": "Wear comfortable walking shoes with sturdy grip; carry personal hydration, electrolyte packs, and sun protection."
        })

    # 7. Shopping / Markets / Bazaars
    elif any(w in clean_desc for w in ["shop", "shopping", "market", "bazaar", "souvenir", "baug", "mall"]):
        suggestions.append({
            "type": "🛍️ Shopping Advice",
            "tag_class": "tip-budget",
            "text": "Browse authentic regional artisan handicrafts and textiles; check multiple stalls to establish fair baseline prices."
        })

    if not suggestions:
        suggestions.append({
            "type": "💡 Tevelo Tip",
            "tag_class": "tip-general",
            "text": "Verify opening schedules in advance and keep ride-hailing and transit navigation apps accessible."
        })

    return suggestions


def _extract_activity_cost(text: str) -> str:
    c_m = re.search(r'(?:₹|Rs\.?|approx\.?|cost[:\s]*|budget[:\s]*~?)[₹\s]*([0-9,]+(?:\s*–\s*[0-9,]+)?)', text, re.IGNORECASE)
    if c_m:
        return f"₹{c_m.group(1)}"
    if "included" in text.lower():
        return "Included in Day Budget"
    return "Included in Day Budget"


def _get_activity_icon(desc: str) -> str:
    l = desc.lower()
    if any(w in l for w in ["flight", "airline", "airport", "plane", "fly"]):
        return "✈️"
    elif any(w in l for w in ["transfer", "taxi", "uber", "cab", "drive", "shuttle", "train", "express"]):
        return "🚕"
    elif any(w in l for w in ["check-in", "check‑in", "hotel", "resort", "stay", "cruise", "disembark"]):
        return "🏨"
    elif any(w in l for w in ["lunch", "dinner", "breakfast", "food", "dining", "cafe", "bánh mì", "pho", "coffee", "brunch", "snack"]):
        return "🍜"
    elif any(w in l for w in ["temple", "museum", "palace", "fort", "shrine", "heritage", "pagoda", "cave", "colosseum", "basilica"]):
        return "🏛️"
    elif any(w in l for w in ["market", "shopping", "bazaar"]):
        return "🛍️"
    elif any(w in l for w in ["trek", "hike", "walk", "park", "garden", "lake", "sunset", "tai chi"]):
        return "👟"
    return "📍"


def _parse_activities_from_block(day_block: str, day_num: int, day_title: str, sec_map: dict = None):
    activities = []
    lines = [l.strip() for l in day_block.split("\n") if l.strip()]

    # 1. Check for markdown table rows
    table_rows = [
        l for l in lines
        if l.startswith("|")
        and not l.startswith("|---")
        and not re.search(r'\|\s*[-:\s|]+\s*\|', l)
        and not (("time" in l.lower() or "step" in l.lower()) and ("activity" in l.lower() or "action" in l.lower() or "cost" in l.lower() or "detail" in l.lower()))
    ]

    if table_rows:
        for r_idx, row in enumerate(table_rows):
            cols = [c.strip() for c in row.split("|") if c.strip()]
            if len(cols) >= 2:
                time_slot = re.sub(r'\*+', '', cols[0]).strip()
                act_desc = cols[1].strip()
                act_cost = cols[2].strip() if len(cols) >= 3 else "Included in Day Budget"
                if act_cost in ["–", "-", ""]:
                    act_cost = "Included in Day Budget"

                short_title, main_desc = split_title_desc(act_desc)
                cat_icon = _get_activity_icon(short_title + " " + act_desc)
                suggs = resolve_contextual_suggestions(act_desc, time_slot, day_num, day_title, sec_map)
                primary_tip = suggs[0]["text"] if suggs else "Verify local timings before visiting."

                activities.append({
                    "id": f"d{day_num}_act{len(activities)}",
                    "time": time_slot or f"Stop #{len(activities) + 1}",
                    "title": short_title,
                    "main_description": main_desc,
                    "full_description": act_desc,
                    "cost": act_cost,
                    "icon": cat_icon,
                    "tip": primary_tip,
                    "suggestions": suggs,
                })
        if activities:
            return activities

    # 2. Check for Numbered List: e.g. "1. **Flight** – ..."
    num_items = [b.strip() for b in re.split(r'(?:^|\n)\s*\d+[\.\)]\s+', day_block) if b.strip()]
    if len(num_items) >= 2 or (len(num_items) == 1 and re.match(r'^\s*\d+[\.\)]\s+', day_block)):
        for idx, item in enumerate(num_items):
            time_slot = f"Stop #{idx + 1}"
            m_time = re.match(r'^\*\*([^*]+)\*\*[:\s–—\-]+(.*)$', item, re.DOTALL)
            if m_time:
                header_part = m_time.group(1).strip()
                body_part = m_time.group(2).strip()
                if any(w in header_part.lower() for w in ["morning", "afternoon", "evening", "night", ":", "am", "pm"]):
                    time_slot = header_part
                    short_t, main_d = split_title_desc(body_part)
                else:
                    short_t = header_part
                    main_d = body_part
            else:
                short_t, main_d = split_title_desc(item)

            cat_icon = _get_activity_icon(short_t + " " + item)
            cost_val = _extract_activity_cost(item)
            suggs = resolve_contextual_suggestions(item, time_slot, day_num, day_title, sec_map)
            primary_tip = suggs[0]["text"] if suggs else "Verify local timings before visiting."

            activities.append({
                "id": f"d{day_num}_act{len(activities)}",
                "time": time_slot,
                "title": short_t,
                "main_description": main_d,
                "full_description": item,
                "cost": cost_val,
                "icon": cat_icon,
                "tip": primary_tip,
                "suggestions": suggs,
            })
        if activities:
            return activities

    # 3. Check for Bullet Points (*, -, •)
    raw_bullets = [b.strip() for b in re.split(r'(?:^|\n)\s*[•\-\*]\s+', day_block) if b.strip()]
    if raw_bullets:
        for idx, bullet in enumerate(raw_bullets):
            time_slot = f"Stop #{idx + 1}"
            m_time = re.match(r'^\*\*([^*]+)\*\*[:\s–—\-]+(.*)$', bullet, re.DOTALL)
            if m_time:
                header_part = m_time.group(1).strip()
                body_part = m_time.group(2).strip()
                if any(w in header_part.lower() for w in ["morning", "afternoon", "evening", "night", ":", "am", "pm"]):
                    time_slot = header_part
                    short_t, main_d = split_title_desc(body_part)
                else:
                    short_t = header_part
                    main_d = body_part
            else:
                short_t, main_d = split_title_desc(bullet)

            cat_icon = _get_activity_icon(short_t + " " + bullet)
            cost_val = _extract_activity_cost(bullet)
            suggs = resolve_contextual_suggestions(bullet, time_slot, day_num, day_title, sec_map)
            primary_tip = suggs[0]["text"] if suggs else "Verify local timings before visiting."

            activities.append({
                "id": f"d{day_num}_act{len(activities)}",
                "time": time_slot,
                "title": short_t,
                "main_description": main_d,
                "full_description": bullet,
                "cost": cost_val,
                "icon": cat_icon,
                "tip": primary_tip,
                "suggestions": suggs,
            })
        if activities:
            return activities

    # 4. Fallback: split by non-empty paragraphs
    paras = [p.strip() for p in day_block.split("\n\n") if p.strip() and not p.strip().startswith("#")]
    for idx, p in enumerate(paras[:6]):
        short_t, main_d = split_title_desc(p)
        suggs = resolve_contextual_suggestions(p, f"Stop #{idx + 1}", day_num, day_title, sec_map)
        activities.append({
            "id": f"d{day_num}_act{len(activities)}",
            "time": f"Stop #{idx + 1}",
            "title": short_t,
            "main_description": main_d,
            "full_description": p,
            "cost": _extract_activity_cost(p),
            "icon": _get_activity_icon(short_t + " " + p),
            "tip": suggs[0]["text"] if suggs else "Verify timings in advance.",
            "suggestions": suggs,
        })

    return activities


def parse_full_dossier(raw_text: str):
    """
    Deconstructs the authoritative travel dossier into structured sections,
    extracting quick-look summary metadata, day-by-day scheduled stops, exact
    time slots, full descriptions, contextual practical tips, and cost estimates.
    Robustly handles horizontal master day tables, vertical day-by-day tables,
    and bullet/numbered lists for any prompt or destination.
    """
    text = _clean_md(raw_text or "")
    if not text:
        return {"title": "", "total_cost": "", "summary": {}, "days": [], "sections": {}}

    # 1. Extract trip title and total cost from dossier header
    title_match = re.search(r'\*\*([^*]+)\*\*', text)
    title = title_match.group(1).strip() if (title_match and len(title_match.group(1).strip()) < 100) else ""

    cost_match = re.search(r'(?:Estimated total cost|Budget|Total estimated spend)[^:\n]*[:≈\s]+\*+\s*([^\*\n]+)', text, flags=re.IGNORECASE)
    total_cost = cost_match.group(1).strip() if cost_match else ""

    # 2. Split sections (## 1. Quick-look, ## 1 Quick-look, ## Quick Overview, etc.)
    section_splits = re.split(r'\n(?=#{1,3}\s+)', text)
    sec_map = {}
    sec_idx = 1
    for s in section_splits:
        sm = re.match(r'#{1,3}\s+(?:(\d+)[\.\)]\s+)?([^\n]+)', s.strip())
        if sm:
            sec_num = int(sm.group(1)) if sm.group(1) else sec_idx
            sec_title = sm.group(2).strip()
            sec_map[sec_num] = {"title": sec_title, "content": s.strip()}
            sec_idx += 1

    # 3. Parse Quick-look Summary key-value table
    summary_data = {}
    summary_block = ""
    for k, v in sec_map.items():
        if any(w in v["title"].lower() for w in ["summary", "overview", "quick"]):
            summary_block = v["content"]
            break
    if not summary_block and 1 in sec_map:
        summary_block = sec_map[1]["content"]
    if not summary_block:
        t_match = re.search(r'(\|.+?\|[\r\n]+\|[-:\s|]+[\r\n]+(?:\|.+?\|[\r\n]+)+)', text)
        if t_match:
            summary_block = t_match.group(1)

    if summary_block:
        for line in summary_block.split("\n"):
            line_str = line.strip()
            if line_str.startswith("|") and not line_str.startswith("|---"):
                cols = [c.strip() for c in line_str.split("|") if c.strip()]
                if len(cols) >= 2:
                    k = re.sub(r'\*+', '', cols[0]).strip()
                    v = cols[1].strip()
                    if k.lower() not in ["item", "parameter", "key", "---"]:
                        summary_data[k] = v

    # 4. Locate Day-by-Day Itinerary Section
    itinerary_content = ""
    for k, v in sec_map.items():
        t_low = v["title"].lower()
        if any(w in t_low for w in ["day", "itinerary", "plan", "schedule"]) and not any(w in t_low for w in ["flight", "hotel", "transport", "guidance", "spending", "note"]):
            itinerary_content = v["content"]
            break
    if not itinerary_content:
        itinerary_content = text

    # Parse both horizontal tables and vertical day sections, then pick the richest
    horiz_days = []
    seen_h_days = set()

    for header_m in re.finditer(r'\|\s*Day\s*\|([^|\n]+(?:\|[^|\n]+)+)\|', text, re.IGNORECASE):
        col_headers = [c.strip() for c in header_m.group(1).split('|') if c.strip()]
        header_end = header_m.end()
        table_chunk = text[header_end:]
        next_sec = re.search(r'\n\s*(?:---|\n\s*##)', table_chunk)
        if next_sec:
            table_chunk = table_chunk[:next_sec.start()]

        row_pat = r'\|\s*\*{0,2}(?:Day\s*)?(\d+)[\s–—\-:.]*([^*|\n]*)\*{0,2}\s*\|(.*?)(?=\n\|\s*\*{0,2}(?:Day\s*)?\d+|\Z)'
        horiz_rows = list(re.finditer(row_pat, table_chunk, flags=re.DOTALL | re.IGNORECASE))

        if len(horiz_rows) >= 2:
            current_days = []
            for idx, hm in enumerate(horiz_rows):
                day_num = int(hm.group(1))
                if day_num == 0:
                    day_num = 1
                if day_num in seen_h_days:
                    continue
                seen_h_days.add(day_num)

                raw_title_cand = hm.group(2).strip()
                cells = [c.strip() for c in hm.group(3).split('|')]
                if cells and not cells[-1]:
                    cells.pop()

                day_title = raw_title_cand
                content_cells = cells
                col_headers_to_use = col_headers
                if col_headers and any(w in col_headers[0].lower() for w in ["city", "focus", "title", "destination"]):
                    if cells:
                        day_title = re.sub(r'\*+', '', cells[0]).strip()
                        content_cells = cells[1:]
                        col_headers_to_use = col_headers[1:]

                if not day_title:
                    day_title = f"Day {day_num} Exploration"

                activities = []
                for c_idx, cell in enumerate(content_cells):
                    col_name = col_headers_to_use[c_idx] if c_idx < len(col_headers_to_use) else f"Slot {c_idx+1}"
                    if cell in ["–", "-", "—", ""]:
                        continue

                    bullets = [b.strip() for b in re.split(r'(?:^|\n)\s*[•\-\*]\s*', cell) if b.strip()]
                    if not bullets and cell:
                        if " → " in cell or " -> " in cell:
                            bullets = [b.strip() for b in re.split(r'\s*[→->➔]\s*', cell) if b.strip()]
                        else:
                            bullets = [cell]

                    for b in bullets:
                        short_t, main_d = split_title_desc(b)
                        suggs = resolve_contextual_suggestions(b, col_name, day_num, day_title, sec_map)
                        primary_tip = suggs[0]["text"] if suggs else "Verify timings in advance."

                        activities.append({
                            "id": f"d{day_num}_act{len(activities)}",
                            "time": col_name,
                            "title": short_t,
                            "main_description": main_d,
                            "full_description": b,
                            "cost": _extract_activity_cost(b),
                            "icon": _get_activity_icon(short_t + " " + b),
                            "tip": primary_tip,
                            "suggestions": suggs,
                        })

                day_icon = "✈️" if day_num == 1 else ("🏠" if idx == len(horiz_rows) - 1 else "🗺️")
                current_days.append({
                    "day_num": day_num,
                    "day_title": day_title,
                    "day_icon": day_icon,
                    "day_estimate": "",
                    "activities": activities,
                })
            if current_days:
                horiz_days = current_days
                break

    # Vertical days parsing
    vert_days = []
    seen_v_days = set()

    day_matches = list(re.finditer(
        r'(?:^|\n)[ \t]*(?:#{1,4}[ \t]*)?(?:\*{1,2}[ \t]*)?Day\s*(\d+)[\s–—\-:.]*([^\*\n#|]*)',
        text,
        flags=re.IGNORECASE,
    ))

    valid_matches = []
    for dm in day_matches:
        m_start = dm.start()
        if text[m_start:m_start+1] == '\n':
            m_start += 1
        line_end = text.find('\n', m_start)
        line_str = text[m_start:line_end if line_end != -1 else len(text)].strip()
        if not line_str.startswith("|"):
            valid_matches.append(dm)

    for idx, dm in enumerate(valid_matches):
        day_num = int(dm.group(1))
        if day_num == 0:
            day_num = 1
        if day_num in seen_v_days:
            continue
        seen_v_days.add(day_num)

        day_title = dm.group(2).strip() if dm.group(2) else f"Day {day_num} Exploration"
        day_title = re.sub(r'[\*_]+$', '', day_title).strip()
        start_pos = dm.end()
        end_pos = valid_matches[idx + 1].start() if idx + 1 < len(valid_matches) else len(text)
        day_block = text[start_pos:end_pos].strip()

        if idx == len(valid_matches) - 1:
            next_h = re.search(r'\n\s*##\s+', day_block)
            if next_h:
                day_block = day_block[:next_h.start()].strip()

        day_est_match = re.search(r'\\\*?\s*\*\*Day\s*\d+\s*estimate:\*\*\s*([^\n]+)', day_block, flags=re.IGNORECASE)
        day_est = day_est_match.group(1).strip() if day_est_match else ""

        acts = _parse_activities_from_block(day_block, day_num, day_title, sec_map)
        day_icon = "✈️" if day_num == 1 else ("🏠" if idx == len(valid_matches) - 1 else "🗺️")

        vert_days.append({
            "day_num": day_num,
            "day_title": day_title,
            "day_icon": day_icon,
            "day_estimate": day_est,
            "activities": acts,
        })

    # Compare and choose the richest representation
    h_acts = sum(len(d["activities"]) for d in horiz_days)
    v_acts = sum(len(d["activities"]) for d in vert_days)

    if v_acts >= h_acts and len(vert_days) >= len(horiz_days) and v_acts > 0:
        chosen_days = vert_days
    elif h_acts > 0:
        chosen_days = horiz_days
    elif v_acts > 0:
        chosen_days = vert_days
    else:
        chosen_days = horiz_days or vert_days

    return {
        "title": title,
        "total_cost": total_cost,
        "summary": summary_data,
        "days": chosen_days,
        "sections": sec_map,
    }


def get_trip_metadata(parsed_dossier: dict, constraints: dict = None, user_query: str = "", trip_data: dict = None):
    """Extract clean, dynamic trip metadata without ANY hardcoded Pune/BLR fallbacks."""
    if constraints is None:
        constraints = {}
    if trip_data is None:
        trip_data = {}

    summary_data = parsed_dossier.get("summary", {})
    journey_days = parsed_dossier.get("days", [])
    total_cost_text = parsed_dossier.get("total_cost", "")
    sec_map = parsed_dossier.get("sections", {})
    dossier_title = parsed_dossier.get("title") or trip_data.get("title", "")
    if dossier_title and any(generic in dossier_title.lower() for generic in ["origin → destination", "origin -> destination", "parameter", "overview", "quick-look", "travel dossier"]):
        dossier_title = ""

    # Origin and Destination
    route_raw = summary_data.get("Origin → Destination") or summary_data.get("Route") or ""
    origin = trip_data.get("origin") or ""
    dest = trip_data.get("destination") or ""

    if not origin or not dest:
        if "→" in route_raw:
            parts = route_raw.split("→")
            if not origin: origin = parts[0].strip()
            if not dest: dest = parts[-1].strip()
        elif "➜" in route_raw:
            parts = route_raw.split("➜")
            if not origin: origin = parts[0].strip()
            if not dest: dest = parts[-1].strip()

    if not origin:
        origin = constraints.get("origin") or ""
    if not dest:
        dest = constraints.get("destination") or ""

    if user_query:
        if not origin:
            from_m = re.search(r'\bfrom\s+([A-Za-z\s]+?)(?:\s+to|\s+with|\s+for|\b|\.|$|\n)', user_query, re.IGNORECASE)
            if from_m:
                origin = from_m.group(1).strip()
        if not dest:
            to_m = re.search(r'\bto\s+([A-Za-z\s,]+?)(?:\s+from|\s+with|\s+for|\b|\.|$|\n)', user_query, re.IGNORECASE)
            if to_m:
                dest = to_m.group(1).strip()

    if dossier_title:
        if not origin:
            o_m = re.search(r'[–—\-]\s*([A-Za-z\s]+?)\s*[✈➜→]', dossier_title)
            if o_m:
                origin = o_m.group(1).strip()
        if not dest:
            d_m = re.search(r'[✈➜→]\s*([^\n\(\)]+)', dossier_title)
            if d_m:
                dest = d_m.group(1).strip()

    if not origin:
        origin = "—"
    if not dest:
        dest = "Curated Destination"

    route_display = f"{origin} ➜ {dest}" if origin != "—" else dest

    # Duration
    duration_display = (
        trip_data.get("duration")
        or summary_data.get("Trip length")
        or summary_data.get("Duration")
        or constraints.get("duration")
    )
    if not duration_display:
        if user_query:
            dur_m = re.search(r'(\d+)[- ]day', user_query, re.IGNORECASE)
            if dur_m:
                duration_display = f"{dur_m.group(1)} Days"
    if not duration_display:
        duration_display = f"{len(journey_days)} Days" if journey_days else "Multi-Day Expedition"

    # Budget
    budget_display = trip_data.get("budget")
    if budget_display == "Standard Planning Estimate":
        budget_display = None

    if not budget_display:
        if "Total (low-end)" in summary_data and "Total (high-end)" in summary_data:
            low = summary_data["Total (low-end)"].replace("*", "").strip()
            high = summary_data["Total (high-end)"].replace("*", "").strip()
            budget_display = f"{low} – {high}"
        elif summary_data.get("Total estimated budget"):
            budget_display = summary_data["Total estimated budget"]
        elif total_cost_text:
            budget_display = total_cost_text
        elif constraints.get("budget"):
            budget_display = constraints["budget"]
        elif user_query:
            b_m = re.search(r'budget\s+(?:of\s+)?([₹$Rs.\d,\s]+(?:k|lakh)?)', user_query, re.IGNORECASE)
            if b_m:
                budget_display = b_m.group(1).strip()
        else:
            budget_display = "Standard Planning Estimate"

    # Style
    style_display = (
        summary_data.get("Travel style")
        or constraints.get("travel_style")
        or (", ".join(constraints.get("special_preferences", [])) if constraints.get("special_preferences") else "")
        or "Curated cultural discovery, sightseeing & regional cuisine"
    )

    # Flight
    flight_display = summary_data.get("Preferred flight")
    if not flight_display:
        for k, v in summary_data.items():
            if any(w in k.lower() for w in ["flight", "airline", "↔", "round-trip"]):
                clean_v = v.replace("*", "").strip()
                flight_display = f"{k} ({clean_v})" if clean_v else k
                break
    if not flight_display and 3 in sec_map:
        t_content = sec_map[3].get("content", "")
        f_m = re.search(r'\|\s*([^|\n]*(?:flight|airline|↔)[^|\n]*)\|\s*([^|\n]+)\|\s*([^|\n]+)', t_content, re.IGNORECASE)
        if f_m:
            flight_display = f"{f_m.group(2).strip()} ({f_m.group(3).strip()})"
    if not flight_display:
        flight_display = f"Direct or connecting scheduled flights to {dest}"

    # Hotel
    hotel_display = summary_data.get("Preferred hotel")
    if not hotel_display:
        for k, v in summary_data.items():
            if any(w in k.lower() for w in ["hotel", "boutique", "resort", "stay"]):
                clean_v = v.replace("*", "").strip()
                hotel_display = f"{k} ({clean_v})" if clean_v else k
                break
    if not hotel_display and 4 in sec_map:
        h_content = sec_map[4].get("content", "")
        g_m = re.search(r'Goal[:\s*]+([^\n\*]+)', h_content, re.IGNORECASE)
        if g_m:
            hotel_display = g_m.group(1).strip()
    if not hotel_display:
        hotel_display = f"Vetted central accommodations in {dest}"

    # Weather
    weather_display = None
    for k, v in summary_data.items():
        if "weather" in k.lower():
            weather_display = v
            break
    if not weather_display:
        for s_num, s_data in sec_map.items():
            content = s_data.get("content", "")
            w_m = re.search(r'\|\s*\*+Weather[^\*|]*\*+\s*\|\s*([^|\n]+)', content, re.IGNORECASE)
            if w_m:
                weather_display = w_m.group(1).strip()
                break
    if not weather_display:
        weather_display = f"Seasonal climate benchmarks for {dest}"

    # Activities
    activities_display = summary_data.get("Key activities")
    if not activities_display:
        if journey_days:
            act_names = [d.get("day_title", "") for d in journey_days[:3] if d.get("day_title")]
            activities_display = ", ".join(act_names) if act_names else f"Key attractions & landmarks in {dest}"
        else:
            activities_display = f"Top attractions and cultural landmarks in {dest}"

    if not dossier_title:
        dossier_title = f"{duration_display} Expedition – {route_display}"

    return {
        "title": dossier_title,
        "origin": origin,
        "destination": dest,
        "route_display": route_display,
        "duration_display": duration_display,
        "budget_display": budget_display,
        "style_display": style_display,
        "flight_display": flight_display,
        "hotel_display": hotel_display,
        "weather_display": weather_display,
        "activities_display": activities_display,
    }

