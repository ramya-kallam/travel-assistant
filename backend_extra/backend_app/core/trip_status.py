from enum import IntEnum

class TripStatus(IntEnum):
    CREATED = 0
    CONSTRAINTS_READY = 1
    POI_INTENT_READY = 2
    PLACES_FETCHED = 3
    PLACES_FILTERED = 4
    ITINERARY_GENERATED = 5
    COMPLETED = 6