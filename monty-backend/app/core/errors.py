"""Domain exceptions shared by verticals.

Services raise these instead of `HTTPException`; `app.main` maps them to HTTP in one handler.
"""


class DomainError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    status_code = 404


class InvalidInputError(DomainError):
    status_code = 422


class RateLimitedError(DomainError):
    status_code = 429


class ExternalServiceError(DomainError):
    status_code = 502
