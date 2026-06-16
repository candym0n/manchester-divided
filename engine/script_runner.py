from engine.engine import GameEngine
from ui.asset_manager import AssetManager

class ScriptRunner:
    # Evaluate a single line XML case condition using eval()
    @staticmethod
    def evaluate_condition(condition_str: str, context: dict) -> bool:
        normalized_cond = condition_str.strip()
        
        if normalized_cond == "default" or not normalized_cond:
            return True

        # Because I just can't let go of C++
        if normalized_cond.startswith("!"):
            normalized_cond = "not " + normalized_cond[1:]
        
        try:
            return bool(eval(normalized_cond, {"__builtins__": None}, context))
        except Exception as e:
            print(f"Script Runner: Condition evaluation crash: '{normalized_cond}' -> {e}")
            return False
    
    # Evaluate a multiline block of inline python code (wrapping in a generator function for possible user input)
    @staticmethod
    def execute_script(script_str: str, context: dict):
        if not script_str.strip():
            return
        
        # Indent script and add function definition to support "yield"
        indented_script = "\n".join(f"  {line}" for line in script_str.splitlines())
        wrapper_code = f"def _run_script_gen():\n{indented_script}\n\ngenerator_instance = _run_script_gen()"
        
        try:
            exec(wrapper_code, context, context)
            return context.get("generator_instance")
        except Exception as e:
            print("Script Runner: Inline Script Runtime Crash:")
            print(" ----------------- CODE ------------------- ")
            print(wrapper_code)
            print(" ------------------------------------------")
            print(f"Error: {e}")
            
            return None
        
    # Construct variables that inline python scripts use
    @staticmethod
    def build_context(engine: GameEngine, target_object=None) -> dict:
        return {
            "current_room": engine.current_room,
            "this": target_object,
            "inventory": engine.inventory,
            
            # Engine helper functions
            "say": engine.say,
            "switch_to_room": engine.switch_to_room,
            "set_room_state": engine.set_room_state,
            "add_to_inventory": engine.add_to_inventory,
            
            # Lambda shortcuts for inline checking functions
            "get_obj": lambda obj_id, room_id=None: ( 
                engine.rooms[room_id].objects.get(obj_id)
                if room_id and room_id in engine.rooms
                else engine.current_room.objects.get(obj_id)
            ),
            "in_inventory": lambda obj_id: any(item.id == obj_id for item in engine.inventory),
            "user_input": engine.prompt_user_input,
            "get_room": lambda room_id: engine.rooms[room_id],
            
            # For audio
            "play_sfx": AssetManager.play_sound,
            
            # All the fancy things that python provides
            "__builtins__": __builtins__
        }

    