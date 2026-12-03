from datetime import date

from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, render

from . import api_client
from .api_client import ApiError

CATEGORIES = ["Welfare", "Cooling Space", "Practical Assistance"]
PRIORITIES = [("low", "Low"), ("medium", "Medium"), ("high", "High")]
VALID_PRIORITY_CODES = {code for code, _ in PRIORITIES}
AREAS = ["Bolton", "Farnworth", "Horwich"]
STATUSES = [("new", "New"), ("in_progress", "In Progress"), ("completed", "Completed")]
BOOKING_SLOTS = [
    ("morning", "Morning (09:00-13:00)"),
    ("afternoon", "Afternoon (13:00-17:00)"),
    ("all_day", "All Day (09:00-17:00)"),
]


def _display_time(value):
    return value[:16].replace("T", " ") if value else ""


def index(request):
    if request.method == "POST":
        action = request.POST.get("action", "create")

        if action == "triage":
            description = request.POST.get("description", "").strip()
            area = request.POST.get("area", AREAS[0])
            if not description:
                messages.error(request, "Enter a description before requesting AI triage.")
                return redirect("dashboard_index")

            try:
                suggestion = api_client.triage_request(description)
                raw_cat = suggestion.get("category") or suggestion.get("suggested_category") or CATEGORIES[0]
                raw_pri = str(suggestion.get("priority") or suggestion.get("suggested_priority") or "medium").lower()
                category = raw_cat if raw_cat in CATEGORIES else CATEGORIES[0]
                priority = raw_pri if raw_pri in VALID_PRIORITY_CODES else "medium"
                rationale = suggestion.get("rationale") or suggestion.get("reason") or "Suggested from request text."
                source = suggestion.get("source") or suggestion.get("mode") or "AI Triage"

                request.session["triage_draft"] = {
                    "description": description,
                    "category": category,
                    "priority": priority,
                    "area": area if area in AREAS else AREAS[0],
                    "rationale": rationale,
                    "source": source,
                }
                messages.info(
                    request,
                    "AI triage suggestion loaded below. Review or adjust before clicking Add.",
                )
            except ApiError as exc:
                request.session["triage_draft"] = {
                    "description": description,
                    "category": request.POST.get("category", CATEGORIES[0]),
                    "priority": request.POST.get("priority", "medium"),
                    "area": area if area in AREAS else AREAS[0],
                    "rationale": "",
                    "source": "",
                }
                messages.error(request, f"AI triage unavailable ({exc}). Select fields manually.")
            return redirect("dashboard_index")

        if action == "update_status":
            try:
                req_id = int(request.POST.get("request_id", 0))
            except ValueError:
                messages.error(request, "Invalid support request ID.")
                return redirect("dashboard_index")

            new_status = request.POST.get("status", "new")
            try:
                api_client.update_request(req_id, {"status": new_status})
                messages.success(request, f"Request #{req_id} status updated to {new_status}.")
            except ApiError as exc:
                messages.error(request, f"Could not update request #{req_id}: {exc}")
            return redirect("dashboard_index")

        if action == "update_centre":
            try:
                centre_id = int(request.POST.get("centre_id", 0))
            except ValueError:
                messages.error(request, "Invalid cooling centre ID.")
                return redirect("dashboard_index")

            new_status = request.POST.get("status", "closed")
            try:
                api_client.update_centre(centre_id, {"status": new_status})
                messages.success(request, f"Cooling centre #{centre_id} marked as {new_status}.")
            except ApiError as exc:
                messages.error(request, f"Could not update centre #{centre_id}: {exc}")
            return redirect("dashboard_index")

        if action == "create_booking":
            try:
                req_id = int(request.POST.get("request_id", 0))
                centre_id = int(request.POST.get("centre_id", 0))
                spaces = int(request.POST.get("spaces_required", 1))
            except ValueError:
                messages.error(request, "Invalid booking parameters.")
                return redirect("dashboard_index")

            payload = {
                "request_id": req_id,
                "centre_id": centre_id,
                "booking_date": request.POST.get("booking_date", "").strip(),
                "time_slot": request.POST.get("time_slot", "morning").strip(),
                "spaces_required": spaces,
            }
            try:
                created = api_client.create_booking(payload)
                messages.success(
                    request,
                    f"Booking #{created.get('booking_id')} confirmed for Request #{req_id}.",
                )
            except ApiError as exc:
                messages.error(request, f"Booking rejected: {exc}")
            return redirect("dashboard_index")

        if action == "update_booking":
            try:
                booking_id = int(request.POST.get("booking_id", 0))
            except ValueError:
                messages.error(request, "Invalid booking ID.")
                return redirect("dashboard_index")

            new_status = request.POST.get("status", "Cancelled")
            try:
                api_client.update_booking(booking_id, {"status": new_status})
                messages.success(request, f"Booking #{booking_id} marked as {new_status}.")
            except ApiError as exc:
                messages.error(request, f"Could not update booking #{booking_id}: {exc}")
            return redirect("dashboard_index")

        if action == "reassign_booking":
            try:
                booking_id = int(request.POST.get("booking_id", 0))
                new_centre_id = int(request.POST.get("centre_id", 0))
            except ValueError:
                messages.error(request, "Invalid reassignment parameters.")
                return redirect("dashboard_index")

            if new_centre_id <= 0:
                messages.error(request, "Select a target open centre to reassign.")
                return redirect("dashboard_index")

            try:
                api_client.update_booking(booking_id, {"centre_id": new_centre_id})
                messages.success(request, f"Booking #{booking_id} reassigned to Centre #{new_centre_id}.")
            except ApiError as exc:
                messages.error(request, f"Reassignment failed: {exc}")
            return redirect("dashboard_index")

        payload = {
            "description": request.POST.get("description", "").strip(),
            "category": request.POST.get("category"),
            "priority": request.POST.get("priority"),
            "area": request.POST.get("area"),
        }
        if not payload["description"]:
            messages.error(request, "Description is required.")
            return redirect("dashboard_index")

        try:
            created = api_client.create_request(payload)
            request.session.pop("triage_draft", None)
            messages.success(request, f"Support request #{created.get('request_id', '')} created.")
        except ApiError as exc:
            messages.error(request, f"Could not create request: {exc}")
        return redirect("dashboard_index")

    triage_draft = request.session.pop("triage_draft", None)

    api_connected = False
    api_error = ""
    support_requests = []
    centres = []
    bookings = []

    try:
        support_requests = api_client.list_requests()
        centres = api_client.list_centres()
        bookings = api_client.list_bookings()
        api_connected = True
    except ApiError as exc:
        api_error = str(exc)

    centres_by_id = {c["centre_id"]: c for c in centres}
    bookings_by_request = {}
    morning_used = {}
    afternoon_used = {}

    for b in bookings:
        centre_info = centres_by_id.get(b.get("centre_id"), {})
        rid = b["request_id"]
        if rid not in bookings_by_request or b.get("status") == "Confirmed":
            bookings_by_request[rid] = b

        if b.get("status") == "Confirmed":
            cid = b.get("centre_id")
            spaces = b.get("spaces_required", 1)
            slot = b.get("time_slot") or b.get("booking_time") or "all_day"
            if slot in ("morning", "09:00-13:00", "all_day", "09:00-17:00"):
                morning_used[cid] = morning_used.get(cid, 0) + spaces
            if slot in ("afternoon", "13:00-17:00", "all_day", "09:00-17:00"):
                afternoon_used[cid] = afternoon_used.get(cid, 0) + spaces

        b["centre_name"] = centre_info.get("name", f"Centre #{b.get('centre_id')}")
        b["centre_status"] = centre_info.get("status", "open")
        b["is_affected_by_closure"] = b.get("status") == "Confirmed" and b["centre_status"] == "closed"

    for centre in centres:
        cid = centre["centre_id"]
        peak_booked = max(morning_used.get(cid, 0), afternoon_used.get(cid, 0))
        centre["booked_spaces"] = peak_booked
        centre["available_spaces"] = max(0, centre.get("capacity", 0) - peak_booked)

    for item in support_requests:
        item["created_at"] = _display_time(item.get("created_at"))
        item["booking"] = bookings_by_request.get(item["request_id"])

    total_count = len(support_requests)
    outstanding_count = sum(1 for r in support_requests if r.get("status") != "completed")
    completed_count = sum(1 for r in support_requests if r.get("status") == "completed")
    confirmed_bookings_count = sum(1 for b in bookings if b.get("status") == "Confirmed")
    affected_bookings_count = sum(1 for b in bookings if b.get("is_affected_by_closure"))

    query = request.GET.get("q", "").strip()
    selected_category = request.GET.get("category", "")
    selected_priority = request.GET.get("priority", "")
    selected_area = request.GET.get("area", "")
    selected_status = request.GET.get("status", "")

    filtered_requests = support_requests
    if query:
        filtered_requests = [r for r in filtered_requests if query.lower() in r.get("description", "").lower()]
    if selected_category:
        filtered_requests = [r for r in filtered_requests if r.get("category") == selected_category]
    if selected_priority:
        filtered_requests = [r for r in filtered_requests if r.get("priority") == selected_priority]
    if selected_area:
        filtered_requests = [r for r in filtered_requests if r.get("area") == selected_area]
    if selected_status:
        filtered_requests = [r for r in filtered_requests if r.get("status") == selected_status]

    bookable_requests = [
        r for r in support_requests
        if r.get("status") != "completed"
        and (r.get("booking") is None or r["booking"].get("status") != "Confirmed")
    ]
    open_centres = [c for c in centres if c.get("status") == "open"]

    return render(
        request,
        "dashboard/index.html",
        {
            "requests": filtered_requests,
            "bookable_requests": bookable_requests,
            "centres": centres,
            "open_centres": open_centres,
            "bookings": bookings,
            "triage_draft": triage_draft,
            "api_connected": api_connected,
            "api_error": api_error,
            "api_url": settings.HEATSHIELD_API_URL,
            "total_count": total_count,
            "outstanding_count": outstanding_count,
            "completed_count": completed_count,
            "confirmed_bookings_count": confirmed_bookings_count,
            "affected_bookings_count": affected_bookings_count,
            "categories": CATEGORIES,
            "priorities": PRIORITIES,
            "areas": AREAS,
            "statuses": STATUSES,
            "booking_slots": BOOKING_SLOTS,
            "today_iso": date.today().isoformat(),
            "filters": {
                "q": query,
                "category": selected_category,
                "priority": selected_priority,
                "area": selected_area,
                "status": selected_status,
            },
        },
    )
