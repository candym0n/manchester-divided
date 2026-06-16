from typing import Dict, List, Optional
from game_types import RoomState, RoomExit
from engine.object import GameObject

class Room:
    def __init__(self, room_id):
        self.id: str = room_id
        self.state: Optional[str] = None # Current state ID
        self.aliases: List[str] = []
        
        self.states_data: Dict[str, RoomState] = {}
        self.objects: Dict[str, GameObject] = {}
        self.exits: Dict[str, RoomExit] = {}
        
        self.map_x = 100
        self.map_y = 100
        
        self.backdrop_src: Optional[str] = None

    def get_description(self):
        if self.state is not None and (state_info := self.states_data.get(self.state)):
            return (state_info.description, state_info.audio_src)
        
        return ("You see nothing unusual.", "")

    def get_image(self):
        if self.state is not None and (state_info := self.states_data.get(self.state)):
            return state_info.image_src
        
        return None

    # Find an object in this room given its name / alias
    def find_object(self, noun_input):
        for obj in self.objects.values():
            if obj.match_alias(noun_input):
                return obj
        return None

    def __repr__(self):
        return f"<Room id='{self.id}' current_state='{self.state}'>"
