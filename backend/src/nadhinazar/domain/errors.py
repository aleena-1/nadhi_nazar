"""Domain and application errors mapped cleanly to HTTP responses."""


class NadhiNazarError(Exception):
    """Base application error."""


class LocalityNotFoundError(NadhiNazarError):
    """Raised when a referenced locality_id does not exist or is inactive."""


class IncidentNotFoundError(NadhiNazarError):
    """Raised when an incident_id does not exist."""


class InvalidInputError(NadhiNazarError):
    """Raised for domain validation failures (e.g., invalid S3 key or status)."""


class PermissionDeniedError(NadhiNazarError):
    """Raised when an authenticated caller lacks the required staff role."""
