"""Domain errors.

These live in their own module so that both the service layer and the DRF
exception handler can import them without a circular import.
"""


class LibraryError(Exception):
    """A rule was broken. The API turns this into a 4xx response."""

    status_code = 400

    def __init__(self, message, code=None):
        super().__init__(message)
        self.message = message
        self.code = code
