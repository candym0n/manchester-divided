import tkinter as tk
from engine.engine import GameEngine
from parser.main_parser import load_game
from ui.interface import GameInterface
from ui.asset_manager import AssetManager
import warnings

XML_FILE_PATH = "assets/xml/ggmu.xml"

def main():
    
    # To make warnings prettier
    warnings.formatwarning = (lambda message, category, filename, lineno, line=None: f"{message}\n")
    
    # Initialize root window
    root = tk.Tk()
    
    # Load the XML file
    world_data = load_game(XML_FILE_PATH)
    
    # Initialize different components
    engine = GameEngine(world_data)
    asset_manager = AssetManager()
    ui = GameInterface(root, engine_ref=engine, asset_manager_ref=asset_manager)
    
    # Start the application loop
    root.mainloop()

if __name__ == "__main__":
    main()
