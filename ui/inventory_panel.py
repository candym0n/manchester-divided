import tkinter as tk
from PIL import ImageTk, Image
from ui.config import *
from engine.engine import GameEngine
from ui.asset_manager import AssetManager

class InventoryPanel(tk.Frame):
    def __init__(self, parent, engine_ref, asset_manager_ref):
        # Initialize tk.Frame
        super().__init__(parent, bg=BACKGROUND_PRIMARY)
        
        self.engine: GameEngine = engine_ref
        self.asset_manager = asset_manager_ref
        self.slot_size = 54
        self.items_allowed = 5
        
        self.images: list[ImageTk.PhotoImage | None] = [None] * self.items_allowed
        
        # Configure a uniform grid of columns in this frame
        for col in range(self.items_allowed):
            self.grid_columnconfigure(col, weight=1, uniform="slots") # All columns with uniform="slots" share same width
        
        # Draw the initial inventory
        self.refresh()
    
    # Clear out old layout graphics and reconstructs slots using active engine data
    def refresh(self):
        # Clean out 
        for element in self.winfo_children():
            element.destroy()
        
        # Pull items list directly from the engine reference state
        current_inv = getattr(self.engine, "inventory", [])
        
        # Pad list out with None to match max length
        padded_items = (current_inv + [None] * self.items_allowed)[:self.items_allowed]
        
        for col, item in enumerate(padded_items):            
            is_empty = item is None
            
            # Highlight populated spaces, while keeping empty ones dull
            bg_color = BACKGROUND_SECONDARY if is_empty else BACKGROUND_TERTIARY
            border_color = BACKGROUND_TERTIARY if is_empty else GLOWING_COLOR
            
            # A canvas for displaying the gameobject + markings (maybe)
            slot_canvas = tk.Canvas(
                self, 
                width=self.slot_size, 
                height=self.slot_size, 
                bg=bg_color, 
                highlightthickness=1,
                highlightbackground=border_color
            )
            slot_canvas.grid(row=0, column=col, padx=4, pady=4, sticky="w")
            
            # Display placeholder text if it is empty
            if is_empty:
                slot_canvas.create_text(
                    self.slot_size//2, self.slot_size//2, 
                    text="Empty",
                    fill=COLOR_TEXT_DIM, 
                    font=("Consolas", 8 if is_empty else 9, "bold" if not is_empty else "normal"),
                    width=self.slot_size-6,
                    justify="center"
                )
            else:
                # If an item is in this slot, render its photo
                if getattr(item, "image_src", None):
                    pil_img = self.asset_manager.get_image(item.image_src)
                    
                    if pil_img:
                        # Get the right width and height
                        img_w, img_h = pil_img.size
                        max_w = self.slot_size - 4
                        max_h = self.slot_size - 4
                        new_size = AssetManager.calculate_aspect_fit(img_w, img_h, max_w, max_h)
                        
                        # Resize the image to fit the slot
                        resized = pil_img.resize(
                            new_size,
                            Image.Resampling.NEAREST
                        )
                        
                        tk_img = ImageTk.PhotoImage(resized)
                        slot_canvas.create_image(self.slot_size // 2, self.slot_size // 2, image=tk_img, anchor="center")
                        self.images[col] = tk_img
                else:
                    # Display alt text as a fallback
                    slot_canvas.create_text(
                        self.slot_size // 2, self.slot_size // 2,
                        text=item.id[:6],
                        fill=COLOR_TEXT_MAIN,
                        font=("Consolas", 9, "bold")
                    )
                    
