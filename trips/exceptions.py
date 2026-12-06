class InvalidTripStateError(Exception):
    """Raised when a trip is asked to move to a status it cannot move to."""