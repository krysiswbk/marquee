"""Small presentation transforms for the Cast ambient lane."""


def gaming_agenda(items, limit=5):
    """Give ordinary gaming updates one shared Cast rotation slot."""
    items = sorted(items, key=lambda item: (str(item.get("starts") or "~"),
                                            str(item.get("title", "")).casefold()))
    if len(items) < 2:
        return None
    visible = items[:max(2, int(limit))]
    first = visible[0]
    return {
        "id": "gaming:ambient-agenda", "source": "gaming", "provider": "gaming",
        "type": "gaming", "subtype": "ambient_agenda",
        "priority": max(int(item.get("priority", 0)) for item in items),
        "title": str(first.get("title", ""))[:120],
        "subtitle": str(first.get("subtitle", ""))[:80], "detail": "",
        "status": "Up next", "starts": first.get("starts", ""),
        "expires": max((str(item.get("expires", "")) for item in items), default=""),
        "targets": ["kiosk"], "castTakeover": False, "eventState": "UPCOMING",
        "rows": [{"title": str(item.get("title", ""))[:120],
                  "when": str(item.get("subtitle", ""))[:80]} for item in visible[1:]],
    }


def calendar_agenda(contexts, limit=5):
    """Collapse ordinary upcoming calendar items into one Cast-sized agenda."""
    items = []
    seen = set()
    for item in contexts:
        if (item.get("type") != "calendar_event" or
                item.get("subtype") == "birthday_rollup" or
                item.get("castTakeover") is True or
                int(item.get("priority", 0)) >= 95 or
                not str(item.get("title", "")).strip()):
            continue
        identity = item.get("id") or (item.get("title"), item.get("starts"))
        if identity in seen:
            continue
        seen.add(identity)
        items.append(item)
    items.sort(key=lambda item: (str(item.get("starts", "")),
                                 str(item.get("title", "")).casefold(),
                                 str(item.get("id", ""))))
    items = items[:max(2, int(limit))]
    if len(items) < 2:
        return None
    rows = [{
        "title": str(item.get("title", "")).strip()[:120],
        "when": str(item.get("subtitle", "")).strip()[:80],
    } for item in items[1:]]
    rows = [row for row in rows if row["title"]]
    if len(rows) + 1 < 2:
        return None
    first = items[0]
    return {
        "id": "calendar:ambient-agenda", "source": "calendar", "provider": "calendar",
        "type": "calendar_event", "subtype": "ambient_agenda",
        "priority": max(int(item.get("priority", 0)) for item in items),
        "relevance": max(int(item.get("relevance", 0)) for item in items),
        "urgency": max(int(item.get("urgency", 0)) for item in items),
        "title": str(first.get("title", "Upcoming"))[:120],
        "subtitle": str(first.get("subtitle", ""))[:80], "detail": "",
        "status": "Up next", "starts": first.get("starts", ""),
        "expires": max((str(item.get("expires", "")) for item in items), default=""),
        "targets": ["kiosk"], "rows": rows, "allDay": False, "location": "",
        "castTakeover": False, "eventState": "UPCOMING",
    }
