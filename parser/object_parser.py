import xml.etree.ElementTree as ET
from typing import List, Dict, Optional
from engine.object import GameObject
from game_types import GameAction, GameCase
from parser.xml_helpers import clean_script_text
from exceptions import *
import warnings

# Parse a global <object> for the entire game into a GameObject
def parse_global_object(obj_element: ET.Element) -> GameObject:
    obj_id = obj_element.get("id")
    
    # Get the aliases
    aliases_attr = obj_element.get("aliases", "")
    global_aliases = [a.strip() for a in aliases_attr.split(",") if a.strip()]
    
    # Create blueprint
    blueprint = GameObject(obj_id, aliases=global_aliases)

    # Extract the image
    img_elem = obj_element.find("image")
    if img_elem is not None:
        blueprint.image_src = img_elem.get("src", None)
    
    return blueprint

# Parse a local <object> for a single room into a GameObject instance
def parse_local_object(obj_element: ET.Element, global_ref: Optional[GameObject] = None) -> GameObject:
    obj_id = obj_element.get("id")
    
    # Initialize with global blueprint if it exists, otherwise start blank
    if global_ref:
        local_obj = GameObject(obj_id, aliases=global_ref.aliases)
        local_obj.image_src = global_ref.image_src
    else:
        local_obj = GameObject(obj_id, aliases=[]) # Start fresh!
    
    # Extract aliases if present
    aliases_attr = obj_element.get("aliases", "")
    if aliases_attr:
        extra_aliases = [a.strip() for a in aliases_attr.split(",") if a.strip()]
 
        # Merge without duplication
        local_obj.aliases = list(set(local_obj.aliases + extra_aliases))
    
    # Check default visibility (default is not visible)
    visible_attr = obj_element.get("visible", "false").lower()
    local_obj.visible = (visible_attr == "true")
    
    # Check for position
    if (obj_x:=obj_element.get("x")) is not None:
        local_obj.x = int(obj_x)
    if (obj_y:=obj_element.get("y")) is not None:
        local_obj.y = int(obj_y)
    if (obj_width:=obj_element.get("width")) is not None:
        local_obj.width = int(obj_width)
    if (obj_height:=obj_element.get("height")) is not None:
        local_obj.height = int(obj_height)
    
    # Check for an image defined locally
    img_elem = obj_element.find("image")
    if img_elem is not None:
        image_src_attr = img_elem.get("src", "").lower()
        if image_src_attr:
            local_obj.image_src = image_src_attr
    
    # Parse room-specific states
    states_elem = obj_element.find("states")
    if states_elem is None:
        #warnings.warn(
        #    f"Object '{obj_id}' is missing <states> element, so it will not have any states associated with it."
        #)
        pass 
    else:
        for state_elem in states_elem.findall("state"):
            # Add it to possible states
            if id:=state_elem.get("id"):
                local_obj.possible_states.append(id)

            # Check if it is the default state
            if state_elem.get("default", "false").lower() == "true":
                if local_obj.state is not None:
                    warnings.warn(
                            f"XML Configuration Warrning: Object '{obj_id}' has multiple states marked as default!"
                            f"(State {local_obj.state} already set to default but state {id} overrides that)",
                            UserWarning
                        )
                local_obj.state = state_elem.get("id")
                
        # If no default was found, just use the first one in the list
        if not local_obj.state and len(states_elem.findall("state")) > 0:
            local_obj.state = local_obj.possible_states[0]
            warnings.warn(
                f"Default state not provided for object '{obj_id}', defaulting to state '{local_obj.state}'",
                UserWarning
            )

    # Parse room specific action scripts and case-conditional logic
    actions_elem = obj_element.find("actions")
    if actions_elem is None:
        raise MissingRequiredElementError(
            f"XML Validation Error: Object '{obj_id}' is missing a required <actions> element."
        )    
    for action_elem in actions_elem.findall("action"):
        verb = action_elem.get("verb", "invalid")
        action_obj = GameAction(verb_id = verb)
        
        # Parse all cases within the <action> element
        for case_elem in action_elem.findall("case"):
            cond = case_elem.get("condition", "default")
            script = clean_script_text(case_elem)
            
            # Construct the case element
            case_obj = GameCase(
                condition=cond,
                script_block=script
            )
            
            # Add it to the action
            action_obj.cases.append(case_obj)
            
        local_obj.actions[verb] = action_obj

    return local_obj
