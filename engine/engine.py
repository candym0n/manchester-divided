from collections import deque
from parser.main_parser import GameWorld
from engine.object import GameObject
from engine.room import Room
from typing import Optional

from ui.asset_manager import AssetManager
import warnings

class GameEngine:
    def __init__(self, game_world: GameWorld):
        # Information from the XML file
        self.rooms = game_world["rooms"]
        self.vocabulary = game_world["vocabulary"]
        self.global_catalog = game_world["global_catalog"]
        self.speakers = game_world.get("speakers", {})
        
        # Runtime player states
        self.current_room: Room
        self.inventory = []
        
        self.last_collected_item: Optional[GameObject] = None
        
        # A queue of text to be displayed by the UI
        self.text_output_queue = deque()
        self.is_printing = False # Value updated by the UI
        
        # Object that is currently speaking
        self.speaker_talking: Optional[GameObject] = None
        
        # The current script generator instance (for blocking UI)
        self.active_script_generator = None
        self._in_quit_flow = False

        # Settings for voiceover
        self.play_voiceover = False

        # Switch to the starting room
        self.switch_to_room("hotelroom") # TODO: Load starting room from XML

    # Append a line of dialogue to the output queue
    def say(self, text: str, speaker: Optional[str] = None, audio: Optional[str] = None):
        prefix = f"[{speaker.upper()}] " if speaker else ""
        self.text_output_queue.append({"text": prefix + text, "audio": audio})

    # TODO: Finish this method
    def process_command(self, command):
        # Import it here to prevent circular dependencies
        from engine.script_runner import ScriptRunner
        
        cleaned_input = command.strip().lower()
        if not cleaned_input:
            return

        # Check for help (but not if help is a command like help matheus)
        is_help_command = False
        if cleaned_input in ["help", "?"]:
            is_help_command = True
        elif cleaned_input.startswith("help ") or cleaned_input.startswith("? "):
            target_str = cleaned_input[5:] if cleaned_input.startswith("help ") else cleaned_input[2:]
            target_str = target_str.strip()
            has_matching_object = False
            for obj in self.current_room.objects.values():
                if obj.id.lower() == target_str or any(alias.lower() == target_str for alias in obj.aliases):
                    has_matching_object = True
                    break
            if not has_matching_object:
                for obj in self.inventory:
                    if obj.id.lower() == target_str or any(alias.lower() == target_str for alias in obj.aliases):
                        has_matching_object = True
                        break
            if not has_matching_object:
                is_help_command = True

        if is_help_command:
            self.print_help()
            return

        # Check for quit
        if cleaned_input in ["quit", "quit game", "exit game", "q"]:
            if getattr(self, "_in_quit_flow", False):
                self.say("Please answer yes or no to the quit prompt.")
                return
            self.say("Are you sure you want to quit the game? (yes/no)")
            prev_generator = self.active_script_generator
            self.active_script_generator = self.quit_game_flow(prev_generator)
            next(self.active_script_generator)
            return

        # Check if a script is waiting for a response. If so, here it is!
        if self.is_blocking:
            self.resume_paused_script(command)
            return

        # -----------------------------
        # Find the verb we want to do 
        # -----------------------------
        verb_id = None
        
        # Sort vocab words by descending length so that "pick up" will be recognized before "pick"
        sorted_vocab = sorted(self.vocabulary.keys(), key=len, reverse=True)
        
        for vocab_phrase in sorted_vocab:
            # If the user typed the verb anywhere then set that as the verb
            if vocab_phrase in cleaned_input:
                verb_id = self.vocabulary[vocab_phrase]
                break
            
        # ------------------------------------------
        # Check if you want to deal with voiceovers
        # ------------------------------------------
        if "voiceover" in cleaned_input or "voice over" in cleaned_input:
            if verb_id == "enable":
                self.say("Enabling voice overs", speaker="setting")
                self.play_voiceover = True
            elif verb_id == "disable":
                self.say("Disabling voice overs", speaker="setting")
                self.play_voiceover = False
                AssetManager.stop_all_current_audio()
            else:
                self.say("Try 'enable voiceover' or 'disable voiceover'")
            return
        
        # -----------------------------------
        # Check if you want to exit the room
        # -----------------------------------
        if verb_id == "exit":
            exits = self.current_room.exits
            target_exit = None
            
            if exits:
                # Find which exit destination room ID or alias is mentioned in the command
                candidates = []
                for dest_id, room_exit in exits.items():
                    dest_room = self.rooms.get(dest_id)
                    if dest_id.lower() in cleaned_input:
                        candidates.append((len(dest_id), room_exit))
                    elif dest_room:
                        for alias in dest_room.aliases:
                            if alias in cleaned_input:
                                candidates.append((len(alias), room_exit))
                
                if candidates:
                    candidates.sort(key=lambda x: x[0], reverse=True)
                    target_exit = candidates[0][1]
            
            # Check if we have verb "exit" but it matches an object rather than a room
            if not target_exit:
                has_object = False
                for obj in self.current_room.objects.values():
                    if obj.id.lower() in cleaned_input or any(alias.lower() in cleaned_input for alias in obj.aliases):
                        has_object = True
                        break
                if not has_object:
                    for obj in self.inventory:
                        if obj.id.lower() in cleaned_input or any(alias.lower() in cleaned_input for alias in obj.aliases):
                            has_object = True
                            break
                if has_object:
                    verb_id = "examine"
                else:
                    if "leave" in cleaned_input or "exit" in cleaned_input:
                        dest_list = []
                        for dest_id in exits:
                            dest_room = self.rooms.get(dest_id)
                            if dest_room and dest_room.aliases:
                                dest_list.append(dest_room.aliases[0].title())
                            else:
                                dest_list.append(dest_id.title())
                        destinations = ", ".join(dest_list) if dest_list else "none"
                        self.say(f"Where do you want to exit to? Try 'exit to [target room]'. (Available destinations: {destinations})")
                        return
                    else:
                        verb_id = "examine"
            
            if target_exit:
                # Evaluate the cases for this exit
                for case in target_exit.cases:
                    context = ScriptRunner.build_context(self)
                    if ScriptRunner.evaluate_condition(case.condition, context):
                        gen = ScriptRunner.execute_script(case.script_block, context)
                        
                        # Handle generator yields (e.g. if the exit script yields user input)
                        if gen is not None:
                            self.active_script_generator = gen
                            try:
                                next(self.active_script_generator)
                            except StopIteration:
                                self.active_script_generator = None
                        break
                return

        # Check for examining the room
        has_examine_verb = any(v in cleaned_input for v in self.vocabulary["examine"]) # TODO: How about not hardcode user-defined words
        if has_examine_verb and "room" in cleaned_input:
            room_desc,room_voiceover = self.current_room.get_description()
            if room_desc:
                self.say(room_desc, audio=room_voiceover)
            return

        # ----------------------------------------
        # Find the object we want to do things to
        # ----------------------------------------
        target_object = None
        
        # Check if any objects have an alias in the input string
        for obj in self.current_room.objects.values():
            # Check the object ID or any of its aliases
            if obj.id.lower() in cleaned_input or any(alias.lower() in cleaned_input for alias in obj.aliases):
                target_object = obj
                break

        # If not found in room, check player inventory
        if not target_object:
            for obj in self.inventory:
                if obj.id.lower() in cleaned_input or any(alias.lower() in cleaned_input for alias in obj.aliases):
                    target_object = obj
                    break

        # Fallback for if no object was found
        if not target_object:
            self.say("Nothing happens. Try 'examine room' instead.")
            return

        # ------------------------------------------
        # Find the action corresponding to that verb
        # ------------------------------------------
        action_cases = None
        
        # If a valid verb was discovered, pull the corresponding actions's cases
        if verb_id:
            action_cases = target_object.get_action_cases(verb_id)

        # If no action was found default back to invalid
        if not action_cases:
            action_cases = target_object.get_action_cases("invalid")

        # If there is no "invalid" case then, so be it. NOTHING HAPPENS.
        if not action_cases:
            self.say(f"Nothing happens.")
            return

        # ----------------------------------------------
        # Determine which case to run from that action
        # ----------------------------------------------
        for case in action_cases:
            # All the helper functions a case needs
            context = ScriptRunner.build_context(self, target_object)
            
            # Check if the condition matches up
            if ScriptRunner.evaluate_condition(case.condition, context):
                gen = ScriptRunner.execute_script(case.script_block, context)
                
                # Check if it is waiting for further execution (maybe UI block)
                if gen is not None:
                    self.active_script_generator = gen
                    try:
                        next(self.active_script_generator)
                    except StopIteration:
                        self.active_script_generator = None
                break

        # In lockerroom, if the room state is not 'view_floor', make sure the morse guide is hidden.
        if self.current_room.id == "lockerroom" and self.current_room.state != "view_floor":
            morse_guide = self.current_room.objects.get("morse_guide")
            if morse_guide and morse_guide.visible:
                morse_guide.hide()
        
    def switch_to_room(self, room_id):
        if room_id not in self.rooms:
            warnings.warn(f"Engine: Attempted to switch to a non-existent room ID: '{room_id}'")
            return
        
        # Stop all audio from the previous room
        AssetManager.stop_all_current_audio()
        
        # Update current_room reference pointer to the new room
        self.current_room = self.rooms[room_id]
        
        # Get and display / playback the new description of the room
        initial_desc,initial_voiceover = self.current_room.get_description()
        if initial_desc:
            self.say(initial_desc,audio=initial_voiceover)
    
        # Playback the ambient sound if any
        if ambience_src:=self.current_room.backdrop_src:
            AssetManager.play_sound(ambience_src, True)
    
    # Change the state of a room and maybe print new descriptions
    def set_room_state(self, room: Room, new_state, print_desc=True):
        if new_state not in room.states_data:
            warnings.warn(f"Engine: Attempting to set state of room '{room.id}' to '{new_state}', which is not defined.")
            return
        
        # Only print if we switched to a new state
        if room.state == new_state:
            print("Switching to the same state")
            return
        
        room.state = new_state
        
        # Only print if we changed state in our room
        if print_desc and room == self.current_room:
            if description_data := room.get_description():
                desc, voiceover = description_data
                self.say(desc, audio=voiceover)
    
    # Add something to the inventory TODO: Add animation as well (maybe)
    def add_to_inventory(self, item):
        if item is not None:
            self.inventory.append(item)
            self.last_collected_item = item
    
    # Push a prompt string to the console display
    def prompt_user_input(self, prompt_text: str):
        self.say(prompt_text)
        # Wait until resume_paused_script to go back
    
    # Send input text back into a waiting inline script generator
    def resume_paused_script(self, user_response: str):
        if self.active_script_generator is None:
            warnings.warn("Engine: Attempting to resume a nonexistant script")
            return
        
        gen = self.active_script_generator
        try:
            gen.send(user_response)
        except StopIteration:
            if self.active_script_generator is gen:
                self.active_script_generator = None
            
            
    # Whether or not we are currently in blocking UI (waiting for user input)
    @property
    def is_blocking(self) -> bool:
        return self.active_script_generator is not None

    def print_help(self):
        self.say("=== HELP & AVAILABLE ACTIONS ===")
        if self.is_blocking:
            if getattr(self, "_in_quit_flow", False):
                self.say("HELP: The game is waiting for confirmation to quit. Please type 'yes' or 'no'.")
            else:
                self.say("HELP: The game is currently waiting for input to a prompt or riddle.")
                self.say("Please enter your response to proceed. Normal commands are temporarily locked.")
        else:
            self.say("STATUS: Normal gameplay. Type commands like 'exit room' or 'talk to matheus'.")
            for obj_id in self.current_room.objects:
                obj = self.current_room.objects[obj_id]
                self.say(f"Available actions for object {obj_id}:")
                for action in obj.actions:
                    action_id = obj.actions[action].verb_id
                    if action_id != "invalid":
                        self.say(f"- {obj.actions[action].verb_id}")
        
        # Exits
        exits = self.current_room.exits
        if exits:
            exit_names = []
            for dest_id in exits.keys():
                dest_room = self.rooms.get(dest_id)
                if dest_room and dest_room.aliases:
                    exit_names.append(f"{dest_room.aliases[0].title()} ('go to {dest_room.aliases[0]}')")
                else:
                    exit_names.append(f"{dest_id.title()} ('go to {dest_id}')")
            self.say("AVAILABLE EXITS: " + ", ".join(exit_names))
        else:
            self.say("AVAILABLE EXITS: None")

    def quit_game_flow(self, prev_generator):
        self._in_quit_flow = True
        response = yield
        self._in_quit_flow = False
        if response and response.strip().lower() in ["yes", "y", "quit", "confirm"]:
            self.say("Quitting game. Goodbye!")
            import os
            os._exit(0)
        else:
            self.say("Resuming game...")
            self.active_script_generator = prev_generator
