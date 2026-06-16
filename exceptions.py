# Base exception for all game configuration XML structure failures.
class GameXMLValidationError(Exception):
    pass

# Raised when a room or object is missing critical structural elements (e.g. actions or states)
class MissingRequiredElementError(GameXMLValidationError):
    pass
