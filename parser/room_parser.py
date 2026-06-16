import xml.etree.ElementTree as ET
from typing import Dict
from engine.room import Room
from engine.object import GameObject
from game_types import RoomState, RoomExit, GameCase
from parser.object_parser import parse_local_object
from parser.xml_helpers import clean_script_text
from exceptions import MissingRequiredElementError
import warnings

# Parse a <room> element into Room, inheriting global object attributes
def parse_room(room_element: ET.Element, global_catalog: Dict[str, GameObject]) -> Room:
    room_id = room_element.get("id")
    room = Room(room_id)
    
    # Get map x and y coords
    room.map_x = int(room_element.get("map_x", "0"))
    room.map_y = int(room_element.get("map_y", "0"))
    
    # Get backdrop audio
    room.backdrop_src = room_element.get("ambience", "")
    
    # Get aliases
    aliases_str = room_element.get("aliases", "")
    room.aliases = [a.strip().lower() for a in aliases_str.split(",") if a.strip()]
    
    # Parse and validate different states
    states_elem = room_element.find("states")
    if states_elem is None or len(states_elem.findall("state")) == 0:
        raise MissingRequiredElementError(
            f"XML Validation Error: Room '{room_id}' is missing a required <states> element. A game without state would be too boring, so I don't allow it."
        )
    for state_elem in states_elem.findall("state"):
        state_id = state_elem.get("id")
        
        if not state_id:
            continue

        # Get the image and description
        image_elem = state_elem.find("image")
        image_src = image_elem.get("src") if image_elem is not None else None
        
        if not image_src:
            raise MissingRequiredElementError(f"State '{state_id}' for room '{room_id}' missing a valid image tag with an src attribute.")
        
        desc_elem = state_elem.find("description")
        description = desc_elem.get("text", "").strip() if desc_elem is not None else ""
        audio_src = desc_elem.get("voiceover", "").strip() if desc_elem is not None else ""

        # Put in custom class
        room.states_data[state_id] = RoomState(
            state_id=state_id,
            description=description,
            image_src=image_src,
            audio_src=audio_src
        )
        
        # Set it as default state if that's what it is
        is_default = state_elem.get("default", "false").lower() == "true"
        if is_default:
            if room.state is not None:
                warnings.warn(
                    f"Room '{room_id}' has multiple states marked as default!"
                    f"(State '{room.state}' already set to default but state {state_id} overrides that)",
                    UserWarning
                )
            room.state = state_id
        
    # Fallback to first state if no default was explicitly defined
    if not room.state:
        room.state = list(room.states_data.keys())[0]
        warnings.warn(
            f"Default state not provided for room '{room.id}', defaulting to '{room.state}'",
            UserWarning
        )
    
    # Parse local objects with blueprints inherited (if necessary)
    objects_elem = room_element.find("objects")
    if objects_elem is None:
        raise MissingRequiredElementError(
            f"XML Configuration Error: Room '{room_id}' is missing a required <objects> element"
        )
    for obj_elem in objects_elem.findall("object"):
        obj_id = obj_elem.get("id")
        
        if not obj_id:
            warnings.warn(
                f"Some objects in room '{room_id}' have no id attribute. They are being ignored.",
                UserWarning
            )
            continue
        
        # Fetch global blueprint if it exists
        global_blueprint = global_catalog.get(obj_id)
        
        # Parse objects using the handy-dandy object parser
        parsed_obj = parse_local_object(obj_elem, global_ref=global_blueprint)
        room.objects[obj_id] = parsed_obj
    
    # Parse room navigation exits
    exits_elem = room_element.find("exits")
    if exits_elem is None:
        raise MissingRequiredElementError(
            f"XML Configuration Error: Room '{room_id}' is missing "
        )
    
    for exit_elem in exits_elem.findall("exit"):
        target = exit_elem.get("target")
        if not target:
            warnings.warn(f"XML Configuration Error: Some exits in room '{room_id}' have no target specified!")
            continue
        room_exit = RoomExit(target_room_id=target)
        
        # Extract case scripts
        for case_elem in exit_elem.findall("case"):
            cond = case_elem.get("condition", "default")
            script = clean_script_text(case_elem)
            
            is_default = cond == "default"
            
            case_obj = GameCase(
                condition=cond,
                script_block=script,
            )
            
            room_exit.cases.append(case_obj)
            
        room.exits[room_exit.target_room_id] = room_exit
    return room
