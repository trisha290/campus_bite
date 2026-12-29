"""Reuse the team's shared exception classes; do not create incompatible copies."""
from campus_bite.exceptions import CampusBiteBaseException, OutOfStockException


class InvalidCartQuantity(CampusBiteBaseException):
    pass


__all__ = ['CampusBiteBaseException', 'OutOfStockException', 'InvalidCartQuantity']
