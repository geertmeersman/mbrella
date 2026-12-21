"""Exceptions for Mbrella."""


class MbrellaException(Exception):
    """Base exception for Mbrella."""


class BadCredentialsException(MbrellaException):
    """Invalid or expired refresh token."""


class MbrellaAuthExpiredException(MbrellaException):
    """All auth methods exhausted — re-authentication required."""


class MbrellaServiceException(MbrellaException):
    """Service error."""
