class AppError(Exception):
    """Base class for expected application errors."""

class InsufficientBalanceError(AppError):
    pass

class FlightUnavailableError(AppError):
    pass

class AuthenticationError(AppError):
    pass

class ValidationError(AppError):
    pass
