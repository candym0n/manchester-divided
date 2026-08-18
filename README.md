# Manchester Divided

**Manchester divided** is a text-based adventure and digital escape room experience. You play as a professional football player at Old Trafford, but this is no ordinary game day. A thief has broken into the stadium, sabotaged the facilities, creating chaos for you and your team. Your goal is to overcome the puzzles and riddles, and make it to the game on time, while preventing the thief from stealing trophies.

## Sub-components
This project is seperated into several sub-components.
1. **Game Engine**: Manages the state of the player, inventory, and room
2. **User Interface**: Handles text rendering, graphics display, and user interaction
3. **Asset Manager**: Loads and caches audio and image files for use within the game engine
4. **XML Parser**: Reads and translates XML data into game logic

## Running the game
1. Install [Python](https://www.python.org/).
2. Install prerequisites with the following command:
    ```bash
    pip install pillow sounddevice soundfile
3. From the root directory run ``` python main.py```

**Note on audio**: While voiceover references remain in the XML file, the raw voiceover audio files have been deleted to preserve anonymity. The code should run fine but may print "file not found" errors.

## Development Team and Acknowledgements
This project was built as a team collaboration. To respect the privacy of the other team members, their names will not be listed here, but their contributions are as follows:
- **Narrative and Visual Design** (2 members): Built the storyline, wrote the room descriptions, designed the puzzles, managed images.
- **Audio Engineering** (1 member): Sourced sound effects and managed voiceover recordings. The voiceover files have been deleted but their references can be found in the XML file.
- **Programmer** (jaydenbascio): Designed and developed the game-engine and its sub-components and integrated the media assets and storyline into a complete, interactive experience


