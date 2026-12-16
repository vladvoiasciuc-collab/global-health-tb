"""Errors of the application's own rules, raised by the services (and, from
lab 5, the machine learning code); the REST controllers turn them into
status codes (404 and 422)."""


class UnknownIndicatorError(LookupError):
    """No indicator has the requested code."""


class InvalidQueryError(ValueError):
    """The query cannot be answered as asked (e.g. the years are reversed)."""


class UnknownAlgorithmError(LookupError):
    """No classification algorithm has the requested key."""
