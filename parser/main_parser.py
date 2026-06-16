import xml.etree.ElementTree as ET
from engine.object import GameObject
from engine.room import Room
from parser.room_parser import parse_room
from parser.object_parser import parse_global_object
from exceptions import MissingRequiredElementError
from typing import TypedDict

# Seperate type class so I can do type hinting
class GameWorld(TypedDict):
    vocabulary: dict[str, str] # Maps words to definitions, like a dictionary should be!
    global_catalog: dict[str, GameObject]
    rooms: dict[str, Room]
    speakers: dict[str, dict]

def load_game(xml_path: str) -> GameWorld:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    
    # Initialize the game data
    game_world: GameWorld = {
        "vocabulary": {}, 
        "global_catalog": {},
        "rooms": {},
        "speakers": {},
    }
    
    # Parse speakers
    speakers_elem = root.find("speakers")
    if speakers_elem is not None:
        for spk_elem in speakers_elem.findall("speaker"):
            if spk_elem is None:
                continue
            spk_id = spk_elem.get("id")
            if spk_id:
                game_world["speakers"][spk_id] = {
                    "id": spk_id,
                    "object_id": spk_elem.get("object_id"),
                    "image": spk_elem.get("image"),
                    "exclude_room": spk_elem.get("exclude_room"),
                    "x": int(x_val) if (x_val := spk_elem.get("x")) else 950,
                    "y": int(y_val) if (y_val := spk_elem.get("y")) else 95,
                    "height": int(h_val) if (h_val := spk_elem.get("height")) else 120,
                }
    
    # Parse vocabulary
    dict_elem = root.find("dictionary")
    if dict_elem is None:
        raise MissingRequiredElementError("XML Validation Error: Missing root <dictionary> element")
    
    for verb_elem in dict_elem.findall("verb"):
        verb_id = verb_elem.get("id")
        
        if not verb_id:
            continue
        
        # Pull every alias into the dictionary
        for alias_elem in verb_elem.findall("alias"):
            alias = alias_elem.text
            
            if alias is not None:
                game_world["vocabulary"][alias] = verb_id
            
            # Also add the verb itself as its own alias
            game_world["vocabulary"][verb_id] = verb_id
    
    # Parse Global Objects Catalog
    global_objs_elem = root.find("objects")
    if global_objs_elem is not None:
        for obj_elem in global_objs_elem.findall("object"):
            blueprint = parse_global_object(obj_elem)
            game_world["global_catalog"][blueprint.id] = blueprint
    
    # Parse all of the rooms in the game
    rooms_elem = root.find("rooms")
    if rooms_elem is None or len(rooms_elem.findall("room")) == 0:
        raise MissingRequiredElementError("XML Validation Error: Game is missing a required <rooms> element.")

    for room_elem in rooms_elem.findall("room"):
        parsed_room = parse_room(room_elem, global_catalog=game_world["global_catalog"])
        game_world["rooms"][parsed_room.id] = parsed_room
    
    return game_world
