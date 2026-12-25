class CampusBiteBaseException(Exception):
    """Base exception for all domain errors."""
    pass

class OutOfStockException(CampusBiteBaseException):
    def __init__(self, shortages):
        self.shortages = shortages  # List of ingredient or item names
        super().__init__(f"Insufficient stock for: {', '.join(shortages)}")

class InvalidOrderStateTransition(CampusBiteBaseException):
    def __init__(self, current_status, attempted_status):
        self.current_status = current_status
        self.attempted_status = attempted_status
        super().__init__(f"Cannot transition order from '{current_status}' to '{attempted_status}'.")

class EmptyCartException(CampusBiteBaseException):
    def __init__(self):
        super().__init__("Cannot checkout with an empty cart.")