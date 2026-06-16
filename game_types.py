from dataclasses import dataclass, field
from typing import List, Optional

# Represents a specific branch of an action based on the current environment
@dataclass
class GameCase:
    condition: str          # The raw Python expression string (e.g., "this.state == 'closed'")
    script_block: str       # The raw Python code to execute if condition is met (e.g., "say(...)")

# Represents a specific thing you do to an object (i.e. <verb> object_name calls 1 action)
@dataclass
class GameAction:
    verb_id: str # The normalized master verb id (e.g. "examine" or "open")
    cases: List[GameCase] = field(default_factory=list)

# Represents a specific visual / textual state a room can be in
@dataclass
class RoomState:
    state_id: str  # Unique identifier for the state (e.g., "no_light")
    image_src: str # Path to the image asset
    
    description: str # The textual narrative printed to the player (for examine and introducing the state)
    audio_src: Optional[str]   # The voiceover for the textual narrative (if present)

@dataclass
class RoomExit:
    target_room_id: str # The destination room identifier (e.g., "infirmary")
    cases: List[GameCase] = field(default_factory=list) # Different cases of what could happen (e.g. you can't leave or you leave successfully)
