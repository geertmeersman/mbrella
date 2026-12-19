"""Exceptions for Mbrella."""


class MbrellaException(Exception):
    """Base exception for Mbrella."""


class BadCredentialsException(MbrellaException):
    """Invalid or expired refresh token."""


class MbrellaServiceException(MbrellaException):
    """Service error."""
