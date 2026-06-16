from game_types import GameAction, GameCase
from typing import Optional

class GameObject:
    def __init__(self, obj_id, aliases=None):
        self.id: str = obj_id
        
        # Combine local aliases with global ones if provided
        self.aliases = aliases if aliases else []
        
        # The state the object is in
        self.state: Optional[str] = None
        self.possible_states: list[str] = []
        
        # For graphics
        self.image_src: Optional[str] = None
        self.visible = True
        self.x = 0
        self.y = 0
        self.width = 0
        self.height = 0
        
        # Things you can do with / to the object
        self.actions: dict[str, GameAction] = {}

    # Check if a name matches this object's name or its alias
    def match_alias(self, name_input):
        normalized = name_input.strip().lower()
        if self.id.lower() == normalized:
            return True
        return any(alias.lower() == normalized for alias in self.aliases)

    # Make the object visible
    def show(self):
        self.visible = True

    # Make the object invisible
    def hide(self):
        self.visible = False

    def get_action_cases(self, verb_id) -> list[GameCase]:
        if verb_id in self.actions:
            return self.actions[verb_id].cases
        
        if "invalid" in self.actions:
            return  self.actions["invalid"].cases
        
        raise LookupError(f"Cannot find case for action {verb_id}")

    def __repr__(self):
        return f"<object id='{self.id}' state='{self.state}' visible={self.visible}>"
