import tkinter as tk
from tkinter import ttk
from PIL import ImageTk, Image
from ui.config import *
from ui.inventory_panel import InventoryPanel
from engine.engine import GameEngine
from ui.asset_manager import AssetManager

# TODO: Don't hardcode this
MINIMAP_SRC = "images/rooms/minimap.png"

# TODO: Fix this goliath of a file and modulaize layout into seperate files
class GameInterface:
    root: tk.Tk
    inventory_panel: InventoryPanel
    
    def __init__(self, root, engine_ref, asset_manager_ref):
        # Bind to other components
        self.engine: GameEngine = engine_ref
        self.asset_manager = asset_manager_ref
        
        # Audio ID from AssetManager of the current speaking voice
        self.current_speaking_audio_id = None
        
        # Setup the root element
        self.root = root
        self.root.title("Text Adventure")
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        if screen_width <= 1280 or screen_height <= 720:
            self.root.state("zoomed")
            self.root.resizable(False, False)
        else:
            self.root.geometry("1280x720")
            self.root.resizable(False, False)
        self.root.configure(bg=BACKGROUND_PRIMARY)
        
        # Setup typewriter effect interval business
        self.typewriter_cancel_id = None
        
        # Keep active references of images to prevent GC from messing things up
        self._hero_images = []
        
        # Setup other elements
        self.setup_styles()
        self.create_layout()
        
        # Start rendering once layout is processed
        self.root.update_idletasks()
        self.update_hero_image()
        self.process_next_queue_item()
        self.update_inventory()

    def setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure(".", background=BACKGROUND_PRIMARY, foreground=COLOR_TEXT_MAIN)
        self.style.configure("TLabel", font=("Consolas", 11, "bold"), foreground=GLOWING_COLOR)
        self.style.configure("TFrame", background=BACKGROUND_PRIMARY)

        self.style.configure(
            "Vertical.TScrollbar",
            gripcount=0,
            background=BACKGROUND_TERTIARY,
            troughcolor=BACKGROUND_PRIMARY,
            bordercolor=BACKGROUND_PRIMARY,
            arrowcolor=COLOR_TEXT_DIM
        )
        
    def create_layout(self):
        # Setup columns and rows for the root container
        self.root.grid_rowconfigure(0, weight=TOP_CANVAS_ROW_WEIGHT)
        self.root.grid_rowconfigure(1, weight=BOTTOM_SECTION_ROW_WEIGHT)
        self.root.grid_columnconfigure(0, weight=1)

        # Setup the top canvas
        self.top_canvas = tk.Canvas(
            self.root, 
            bg=BACKGROUND_SECONDARY, 
            highlightthickness=1, 
            highlightbackground=BACKGROUND_TERTIARY,
            width=1248,
            height=291
        )
        self.top_canvas.grid(row=0, column=0, sticky="nsew", padx=PAD_EX, pady=(PAD_EX, PAD_IN))

        self.top_canvas.bind("<Configure>", lambda event: self.update_hero_image())

        # Setup the bottom container (text adventure and map + inventory)
        bottom_container = ttk.Frame(self.root, padding=(PAD_EX, 0, PAD_EX, PAD_EX))
        bottom_container.grid(row=1, column=0, sticky="nsew")
        
        bottom_container.grid_columnconfigure(0, weight=BOTTOM_LEFT_COL_WEIGHT)
        bottom_container.grid_columnconfigure(1, weight=BOTTOM_RIGHT_COL_WEIGHT)
        
        bottom_container.grid_rowconfigure(0, weight=0)
        bottom_container.grid_rowconfigure(1, weight=TEXT_DISPLAY_ROW_WEIGHT)
        bottom_container.grid_rowconfigure(2, weight=INPUT_FIELD_ROW_WEIGHT)

        # Header frame for story label and voiceover toggle
        story_header_frame = ttk.Frame(bottom_container)
        story_header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        story_header_frame.grid_columnconfigure(0, weight=1)
        
        story_label = ttk.Label(story_header_frame, text="--- Text Adventure ---", anchor="center")
        story_label.grid(row=0, column=0, sticky="ew")
        
        self.voiceover_var = tk.BooleanVar(value=self.engine.play_voiceover)
        self.voiceover_checkbox = tk.Checkbutton(
            story_header_frame,
            text="Voiceover",
            variable=self.voiceover_var,
            command=self.toggle_voiceover_from_checkbox,
            bg=BACKGROUND_PRIMARY,
            fg=COLOR_TEXT_MAIN,
            activebackground=BACKGROUND_PRIMARY,
            selectcolor=BACKGROUND_PRIMARY,
        )
        self.voiceover_checkbox.grid(row=0, column=1, padx=(5, 10), sticky="e")

        inv_label = ttk.Label(bottom_container, text="--- Minimap and Inventory ---", anchor="center")
        inv_label.grid(row=0, column=1, sticky="ew", pady=(0, 4), padx=(PAD_IN, 0))
        
        # Story Box + Input
        story_frame = ttk.Frame(bottom_container)
        story_frame.grid(row=1, column=0, sticky="nsew", padx=(0, PAD_IN), pady=(0, PAD_IN))
        story_frame.grid_columnconfigure(0, weight=1)
        story_frame.grid_rowconfigure(0, weight=1)

        self.story_display = tk.Text(
            story_frame, wrap="word", bg=BACKGROUND_SECONDARY, fg=COLOR_TEXT_MAIN, 
            font=("Consolas", STORY_SIZE), state="disabled", padx=PAD_STORY, pady=PAD_STORY, 
            height=1, bd=1, relief="flat", highlightbackground=BACKGROUND_TERTIARY, highlightthickness=1
        )
        self.story_display.grid(row=0, column=0, sticky="nsew")
        
        # Set up fancy-dancy tags for fancy-dancy text-adventure text
        self.story_display.tag_config("cmd", foreground=GLOWING_COLOR)
        
        scrollbar = ttk.Scrollbar(story_frame, command=self.story_display.yview)
        self.story_display['yscrollcommand'] = scrollbar.set
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Input with custom frame so the style matches
        input_frame = tk.Frame(bottom_container, bg=BACKGROUND_TERTIARY, bd=1)
        input_frame.grid(row=2, column=0, sticky="ew", padx=(0, PAD_IN), ipady=4)
        
        self.input_prompt = tk.Label(input_frame, text=" > ", font=("Consolas", INPUT_SIZE), bg=BACKGROUND_TERTIARY, fg=GLOWING_COLOR)
        self.input_prompt.pack(side="left", padx=(5, 0))

        self.input_field = tk.Entry(
            input_frame, bg=BACKGROUND_TERTIARY, fg=COLOR_TEXT_MAIN, 
            insertbackground=GLOWING_COLOR, font=("Consolas", INPUT_SIZE), bd=0, highlightthickness=0
        )
        self.input_field.pack(side="left", fill="x", expand=True, padx=5, ipady=4)
        self.input_field.bind("<Return>", self.on_input_submit)

        # Map Panel
        self.map_canvas = tk.Canvas(
            bottom_container, bg=BACKGROUND_SECONDARY, highlightthickness=1, 
            highlightbackground=BACKGROUND_TERTIARY
        )
        self.map_canvas.grid(row=1, column=1, sticky="nsew", padx=(PAD_IN, 0), pady=(0, PAD_IN))
        self.map_canvas.bind("<Configure>", lambda event: self.update_map())
        
        # Inventory Subsystem Container
        self.inventory_panel = InventoryPanel(bottom_container, self.engine, self.asset_manager)
        self.inventory_panel.grid(row=2, column=1, sticky="nsew", padx=(PAD_IN, 0))
        
    # Clear the story display
    def clear_story(self):
        self.story_display.config(state="normal")
        self.story_display.delete("1.0", tk.END)
        self.story_display.config(state="disabled")

    # Clears canvas and draws EVERYTHING REQUIRED onto the hero image
    def update_hero_image(self):
        # Hack because I'm running out of time
        self.update_map()
        
        # Clear everything
        self.top_canvas.delete("all")
        self._hero_images.clear()
        canvas_width = self.top_canvas.winfo_width()
        canvas_height = self.top_canvas.winfo_height()
        
        # Fallback values if window is starting up and dimensions are 1x1
        if canvas_width <= 1: canvas_width = 1024
        if canvas_height <= 1: canvas_height = 237
        
        # Render background based on current room state
        room = self.engine.current_room
        bg_path = room.get_image()
        if bg_path:
            try:
                bg_pil = self.asset_manager.get_image(bg_path)
                new_size = AssetManager.calculate_aspect_fit(bg_pil.width, bg_pil.height, canvas_width, canvas_height)
                resized_bg = bg_pil.resize(new_size, Image.Resampling.LANCZOS) # LANCZOS is the best
                bg_tk = ImageTk.PhotoImage(resized_bg)
                
                # Center the room image
                self.top_canvas.create_image(canvas_width // 2, canvas_height // 2, image=bg_tk, anchor="center")
                self._hero_images.append(bg_tk) # So that the GC doesn't mess things up
            except Exception as e:
                print(f"Error rendering background '{bg_path}': {e}")
        
        # Render all visible objects at their coordinates
        for obj in room.objects.values():
            # If the object is currently in the inventory, do not render it in the room unless it is visible
            if any(item.id == obj.id for item in self.engine.inventory) and not obj.visible:
                continue
            if obj.visible and obj.image_src:
                try:
                    obj_pil = self.asset_manager.get_image(obj.image_src)
                    
                    img_w, img_h = obj_pil.width, obj_pil.height
                    
                    # Dynamic sizing to maintain aspect ratio (if necessary)
                    if obj.width > 0 and obj.height > 0:
                        w, h = obj.width, obj.height
                    elif obj.width > 0:
                        w = obj.width
                        h = int(w * (img_h / img_w))
                    elif obj.height > 0:
                        h = obj.height
                        w = int(h * (img_w / img_h))
                    else:
                        w, h = img_w, img_h
                    
                    resized_obj = obj_pil.resize((w, h), Image.Resampling.LANCZOS)
                    obj_tk = ImageTk.PhotoImage(resized_obj)
                    
                    self.top_canvas.create_image(obj.x, obj.y, image=obj_tk, anchor="nw")
                    self._hero_images.append(obj_tk)
                except Exception as e:
                    print(f"Error rendering object '{obj.id}': {e}")

        # Render a big "collected item" thang if you just collected an item
        if getattr(self.engine, "last_collected_item", None):
            item = self.engine.last_collected_item
            if item is not None and item.image_src is not None:
                try:
                    item_pil = self.asset_manager.get_image(item.image_src)
                    resized_item = item_pil.resize((200, 200), Image.Resampling.LANCZOS)
                    item_tk = ImageTk.PhotoImage(resized_item)
                    # Card background
                    self.top_canvas.create_rectangle(
                        canvas_width // 2 - 120, canvas_height // 2 - 140,
                        canvas_width // 2 + 120, canvas_height // 2 + 120,
                        fill="#1a1a1a", outline=GLOWING_COLOR, width=2
                    )
                    # Announcement Text
                    self.top_canvas.create_text(
                        canvas_width // 2, canvas_height // 2 - 110,
                        text=f"COLLECTED: {item.id.replace('_', ' ').upper()}",
                        fill=COLOR_TEXT_MAIN, font=("Consolas", 12, "bold")
                    )
                    # Render image inside the card
                    self.top_canvas.create_image(canvas_width // 2, canvas_height // 2, image=item_tk, anchor="center")
                    self._hero_images.append(item_tk)
                    # Schedule overlay removal after 2.5 seconds
                    self.root.after(2500, self.clear_collected_overlay)
                except Exception as e:
                    print(f"Error displaying collection popup: {e}")

        # Render talking speaker overlay if configured in the XML
        active_speaker = getattr(self.engine, "speaker_talking", None)
        if active_speaker and active_speaker in self.engine.speakers:
            spk_cfg = self.engine.speakers[active_speaker]
            img_path = spk_cfg.get("image")
            if img_path:
                try:
                    obj_pil = self.asset_manager.get_image(img_path)
                    h = spk_cfg.get("height", 120)
                    w = int(h * (obj_pil.width / obj_pil.height))
                    resized_obj = obj_pil.resize((w, h), Image.Resampling.LANCZOS)
                    obj_tk = ImageTk.PhotoImage(resized_obj)
                    x = spk_cfg.get("x", 950)
                    y = spk_cfg.get("y", 95)
                    self.top_canvas.create_image(x, y, image=obj_tk, anchor="nw")
                    self._hero_images.append(obj_tk)
                except Exception as e:
                    print(f"Error rendering talking speaker '{active_speaker}': {e}")
                    
    # Clear collection flag and hide overlay
    def clear_collected_overlay(self):
        self.engine.last_collected_item = None
        self.update_hero_image()

    # Update the map image
    def update_map(self):
        # Clear everything
        self.map_canvas.delete("all")
        
        canvas_width = self.map_canvas.winfo_width()
        canvas_height = self.map_canvas.winfo_height()
        
        # Fallback values if window is starting up
        if canvas_width <= 1: canvas_width = 300
        if canvas_height <= 1: canvas_height = 300
        
        try:
            # Get a resized version of the minimap
            map_pil = self.asset_manager.get_image(MINIMAP_SRC)
            
            # Maintain the aspect ratio while fitting in canvas
            new_size = AssetManager.calculate_aspect_fit(map_pil.width, map_pil.height, canvas_width, canvas_height)
            resized_map = map_pil.resize(new_size, Image.Resampling.LANCZOS)
            map_tk = ImageTk.PhotoImage(resized_map)
            
            # Center and draw the minimap background
            self.map_canvas.create_image(
                canvas_width // 2, 
                canvas_height // 2, 
                image=map_tk, 
                anchor="center"
            )
            
            # Prevent the GC from messing things up
            self._map_image = map_tk
            
        except Exception as e:
            print(f"Error rendering minimap background: {e}")
            
        # Draw a red dot at the current room
        dot_x, dot_y = self.engine.current_room.map_x, self.engine.current_room.map_y
        radius = 10
        
        self.map_canvas.create_oval(
            dot_x - radius, dot_y - radius,
            dot_x + radius, dot_y + radius,
            fill="red",
            outline="white",  # Optional outline for visual pop/visibility over dark maps
            width=1
        )

    # Update inventory elements to reflect the array
    def update_inventory(self):
        self.inventory_panel.refresh()

    # -----------------------------
    # Story box and input handling
    # -----------------------------

    # Pull the next line from the engine state deque and start printing
    def show_speaker_room_object(self, speaker_id):
        if speaker_id and speaker_id in self.engine.speakers:
            spk_cfg = self.engine.speakers[speaker_id]
            
            # Check if this speaker's object is in the inventory
            obj_id = spk_cfg.get("object_id")
            if obj_id and any(item.id == obj_id for item in self.engine.inventory):
                return
            
            # Check if this speaker room object should be excluded in the current room
            exclude_room = spk_cfg.get("exclude_room")
            if exclude_room:
                excluded_rooms = [r.strip().lower() for r in exclude_room.split(",") if r.strip()]
                if self.engine.current_room.id.lower() in excluded_rooms:
                    return
            
            if obj_id:
                obj = self.engine.current_room.objects.get(obj_id)
                if obj:
                    obj.show()

    def hide_speaker_room_object(self, speaker_id):
        if speaker_id and speaker_id in self.engine.speakers:
            spk_cfg = self.engine.speakers[speaker_id]
            
            # Check if this speaker's object is in the inventory
            obj_id = spk_cfg.get("object_id")
            if obj_id and any(item.id == obj_id for item in self.engine.inventory):
                return
            
            # Check if this speaker room object should be excluded in the current room
            exclude_room = spk_cfg.get("exclude_room")
            if exclude_room:
                excluded_rooms = [r.strip().lower() for r in exclude_room.split(",") if r.strip()]
                if self.engine.current_room.id.lower() in excluded_rooms:
                    return
            
            if obj_id:
                obj = self.engine.current_room.objects.get(obj_id)
                if obj:
                    obj.hide()

    def toggle_voiceover_from_checkbox(self):
        enabled = self.voiceover_var.get()
        self.engine.play_voiceover = enabled
        if not enabled:
            AssetManager.stop_all_current_audio()
            self.audio_end_time = 0.0

    def process_next_queue_item(self):
        # Check if we have nothing else to print
        if not self.engine.text_output_queue:
            self.engine.is_printing = False
            if getattr(self, "current_speaker_id", None):
                self.hide_speaker_room_object(self.current_speaker_id)
                self.current_speaker_id = None
            if getattr(self.engine, "speaker_talking", None):
                self.engine.speaker_talking = None
            self.update_hero_image()
            return

        # Start printing the first line from the FIFO
        self.engine.is_printing = True
        queue_item = self.engine.text_output_queue.popleft()
        self.current_line_text = queue_item["text"]
        self.current_line_audio = queue_item["audio"]
        
        # Start playing audio if enabled
        self.audio_end_time = 0.0
        if self.current_line_audio and getattr(self.engine, "play_voiceover", True):
            id, duration = AssetManager.play_sound(self.current_line_audio)
            if duration > 0:
                import time
                self.audio_end_time = time.time() + duration
                self.current_speaking_audio_id = id

        # Hide previous speaker's room object
        if getattr(self, "current_speaker_id", None):
            self.hide_speaker_room_object(self.current_speaker_id)
            self.current_speaker_id = None
        
        # Check if a configured speaker is talking
        speaker_id = None
        if self.current_line_text.startswith("[") and "] " in self.current_line_text:
            idx = self.current_line_text.find("] ")
            speaker_id = self.current_line_text[1:idx].lower()
            
        self.current_speaker_id = speaker_id
        if speaker_id:
            self.show_speaker_room_object(speaker_id)

        if speaker_id and speaker_id in self.engine.speakers:
            spk_cfg = self.engine.speakers[speaker_id]
            
            # Check inventory condition
            obj_id = spk_cfg.get("object_id")
            has_obj = True
            if obj_id:
                has_obj = any(item.id == obj_id for item in self.engine.inventory)
                
            # Check room exclusion
            exclude_room = spk_cfg.get("exclude_room")
            not_excluded = True
            if exclude_room:
                not_excluded = (self.engine.current_room.id != exclude_room)
                
            if has_obj and not_excluded:
                self.engine.speaker_talking = speaker_id
                self.update_hero_image()
            else:
                self.engine.speaker_talking = None
                self.update_hero_image()
        else:
            if getattr(self.engine, "speaker_talking", None):
                self.engine.speaker_talking = None
                self.update_hero_image()

        self.char_index = 0
        
        self.story_display.config(state="normal")
        if self.story_display.get("1.0", "end-1c").strip():
            self.story_display.insert(tk.END, "\n\n")

        self.typewriter_tick()

    # Append a single character onto the screen, recursively scheduling ticks
    def typewriter_tick(self):
        if self.char_index < len(self.current_line_text): # We still have characters in the current line
            char = self.current_line_text[self.char_index]
            self.story_display.insert(tk.END, char)
            self.story_display.see(tk.END)
            self.char_index += 1
            self.typewriter_cancel_id = self.root.after(25, self.typewriter_tick)
        else: # We have finished typing the current line. Now wait for audio
            self.check_audio_and_proceed()

    # Check if current audio is finished and if so move onto the next line
    def check_audio_and_proceed(self):
        import time
        remaining = getattr(self, "audio_end_time", 0.0) - time.time()
        if remaining > 0:
            self.typewriter_cancel_id = self.root.after(50, self.check_audio_and_proceed)
        else:
            self.proceed_to_next_line()

    def proceed_to_next_line(self):
        self.story_display.config(state="disabled")
        if self.engine.text_output_queue: # Wait... but we still have more lines to print
            self.typewriter_cancel_id = self.root.after(100, self.process_next_queue_item) # Essentially setTimeout
        else: # Finally! No more lines to print. We are done :)
            self.engine.is_printing = False
            
            # Hide the speaker if any
            if getattr(self, "current_speaker_id", None):
                self.hide_speaker_room_object(self.current_speaker_id)
                self.current_speaker_id = None
            if getattr(self.engine, "speaker_talking", None):
                self.engine.speaker_talking = None
                self.update_hero_image()

    # Skip typewriter animation and dump everything in the queue into the story display
    def skip_current_animation(self):
        # Cancel the interval for the next typewriter tick
        if self.typewriter_cancel_id:
            self.root.after_cancel(self.typewriter_cancel_id) # Essentially clearInterval
            self.typewriter_cancel_id = None
        
        # Stop the current speaker
        if self.current_speaking_audio_id:
            AssetManager.stop_sound(self.current_speaking_audio_id)
            self.current_speaking_audio_id = None
        self.audio_end_time = 0.0
        
        remaining_current_line = self.current_line_text[self.char_index:]
        remaining_text = remaining_current_line
        
        # Drain EVERYTHING left in the engine's queue
        while self.engine.text_output_queue:
            item = self.engine.text_output_queue.popleft()
            remaining_text += "\n\n" + item["text"]
            
        # Insert the entire text to the screen at once
        if remaining_text:
            self.story_display.insert(tk.END, remaining_text)
        
        # Scroll to the bottom of the display
        self.story_display.see(tk.END)
        self.story_display.config(state="disabled")
        self.engine.is_printing = False
        
        if getattr(self, "current_speaker_id", None):
            self.hide_speaker_room_object(self.current_speaker_id)
            self.current_speaker_id = None
        if getattr(self.engine, "speaker_talking", None):
            self.engine.speaker_talking = None
            self.update_hero_image()

    def on_input_submit(self, event):
        command = self.input_field.get().strip()
        
        # If we are still typing just skip the typewriting animation
        if self.engine.is_printing:
            self.skip_current_animation()
            return
        
        # Handle regular command processing
        if command:
            self.input_field.delete(0, tk.END)
            
            # Show the input on the screen
            self.story_display.config(state="normal")
            if self.story_display.get("1.0", "end-1c").strip():
                self.story_display.insert(tk.END, "\n")
            self.story_display.insert(tk.END, f"> {command}", "cmd")
            self.story_display.config(state="disabled")
            
            # Process the commmand
            self.engine.process_command(command)
            
            # Update the UI state in case of change
            self.voiceover_var.set(self.engine.play_voiceover)
            self.update_hero_image()
            self.process_next_queue_item()
            self.update_inventory()
