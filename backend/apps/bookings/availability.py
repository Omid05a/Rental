from django.db.models import Q
from django.utils import timezone

from .models import BLOCKING_STATUSES, Booking

AVAILABLE = {
    "state": "available",
    "busy_until": None,
    "free_by": None,
    "overdue": False,
}


def summarize_bookings(bookings, now):
    """Current state of one vehicle from its blocking bookings (sorted by start).

    - rented: a trip is in progress
    - reserved: a confirmed booking whose period has started
    - available: only future bookings, or none
    Back-to-back bookings closer than the buffer are chained, so the release
    time is when the vehicle is really free again. free_by includes the buffer
    after the last booking, which also covers a small delay in the return.
    """
    current_index = next(
        (
            index
            for index, booking in enumerate(bookings)
            if booking["status"] == Booking.Status.ACTIVE
        ),
        None,
    )
    if current_index is None:
        current_index = next(
            (
                index
                for index, booking in enumerate(bookings)
                if booking["start_at"] <= now
            ),
            None,
        )
    if current_index is None:
        return AVAILABLE

    current = bookings[current_index]
    busy_until = current["end_at"]
    free_by = current["blocked_until"]
    for later in bookings[current_index + 1 :]:
        if later["start_at"] > free_by:
            break
        busy_until = later["end_at"]
        free_by = later["blocked_until"]

    rented = current["status"] == Booking.Status.ACTIVE
    return {
        "state": "rented" if rented else "reserved",
        "busy_until": busy_until,
        "free_by": free_by,
        "overdue": rented and current["end_at"] < now,
    }


def availability_for(vehicle_ids, now=None):
    """Maps vehicle id to its current availability, with a single query."""
    now = now or timezone.now()
    rows = (
        Booking.objects.filter(
            vehicle_id__in=vehicle_ids, status__in=BLOCKING_STATUSES
        )
        # A trip that is still active blocks the vehicle even after its end.
        .filter(Q(status=Booking.Status.ACTIVE) | Q(blocked_until__gt=now))
        .order_by("vehicle_id", "start_at")
        .values("vehicle_id", "status", "start_at", "end_at", "blocked_until")
    )

    grouped = {}
    for row in rows:
        grouped.setdefault(row["vehicle_id"], []).append(row)

    return {
        vehicle_id: summarize_bookings(bookings, now)
        for vehicle_id, bookings in grouped.items()
    }
