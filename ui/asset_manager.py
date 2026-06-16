import os
import uuid
import warnings
from PIL import Image
import soundfile as sf
import sounddevice as sd
import numpy as np

ASSET_BASE_PATH = "assets/"

class AssetManager:
    _current_plays = {}
    
    def __init__(self):
        # Permanent cache for globally accessible items
        self._image_cache = {}
    
    # Fetch an image from RAM cache, or load from disk (and cache) if missing
    def get_image(self, file_path: str) -> Image.Image:
        if not file_path:
            raise ValueError(f"Asset Manager: File path cannot be empty")
        
        file_path = ASSET_BASE_PATH + file_path
        
        # Return instantly if already in memory
        if file_path in self._image_cache:
            return self._image_cache[file_path] # Easy!
        
        # Get from disk otherwise
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Asset Manager: File path not found: '{file_path}'")

        # Open the image as PIL Image instnace
        img = Image.open(file_path)
        self._image_cache[file_path] = img
        print(f"Asset Manager: Successfully loaded image '{file_path}'")
        return img
    
    # Calculate the new (width, height) for an image to fit within a bound while maintaining aspect ratio
    @staticmethod
    def calculate_aspect_fit(img_width: int, img_height: int, target_width: int, target_height: int) -> tuple[int, int]:
        # Edge case handling for division by zero or invalid inputs
        if img_width <= 0 or img_height <= 0 or target_width <= 0 or target_height <= 0:
            return (0, 0)

        # Determine the restrictive scale factor 
        scale = min(target_width / img_width, target_height / img_height)
        
        # Multiply and round down to integers, ensuring at least 1 pixel wide/high
        new_width = max(1, int(img_width * scale))
        new_height = max(1, int(img_height * scale))
        
        return (new_width, new_height)
    
    # Play a 32-bit sound file asynchronously with looping, returns durations in seconds
    @classmethod
    def play_sound(cls, file_path: str, loop: bool = False) -> tuple[str, float]:
        try:
            # Get the data from the file
            full_path = ASSET_BASE_PATH + file_path
            data, fs = sf.read(full_path, dtype="float32")
            duration = len(data) / fs
            
            # CRITICAL FIX: Ensure data is always 2D (frames, channels) to match outdata shape
            if data.ndim == 1:
                data = data[:, np.newaxis] # Requires 'import numpy as np'
            
            channels = data.shape[1]
            sound_id = str(uuid.uuid4())

            if loop: 
                current_frame = 0

                def loop_callback(outdata, frames, time_info, status):
                    nonlocal current_frame
                    if status:
                        print(status)
                    
                    remainder = len(data) - current_frame
                    if remainder >= frames:
                        outdata[:] = data[current_frame:current_frame + frames]
                        current_frame += frames
                    else:
                        outdata[:remainder] = data[current_frame:]
                        outdata[remainder:] = data[:frames - remainder]
                        current_frame = frames - remainder

                stream = sd.OutputStream(samplerate=fs, channels=channels, callback=loop_callback)
                stream.start()
                cls._current_plays[sound_id] = stream
            
            else: 
                current_frame = 0

                def single_callback(outdata, frames, time_info, status):
                    nonlocal current_frame
                    if status:
                        print(status)
                    
                    remainder = len(data) - current_frame
                    if remainder >= frames:
                        outdata[:] = data[current_frame:current_frame + frames]
                        current_frame += frames
                    else:
                        outdata[:remainder] = data[current_frame:]
                        outdata[remainder:] = 0  # Fill remaining buffer with silence
                        raise sd.CallbackStop  # Cleanly stop the stream

                stream = sd.OutputStream(samplerate=fs, channels=channels, callback=single_callback)
                stream.start()
                cls._current_plays[sound_id] = stream

            print(f"Asset Manager: Playing sound '{sound_id}' with src '{file_path}'")
            return sound_id, duration

        except Exception as e:
            print(f"Error playing sound: {e}")
            return "", 0.0
            
    # Stop a specific sound currently being tracked given its ID
    @classmethod
    def stop_sound(cls, sound_id: str) -> bool:
        stream = cls._current_plays.pop(sound_id, None)
        if stream:
            try:
                stream.stop()
                stream.close()
                return True
            except Exception as e:
                warnings.warn(f"Asset Manager: Failed to stop audio stream {sound_id}. Error: {e}")
                return False
        return False
    
    # Stop all sounds currently being tracked
    @classmethod
    def stop_all_current_audio(cls):
        try:
            for sound_id in list(cls._current_plays.keys()):
                cls.stop_sound(sound_id)
        except Exception as e:
            warnings.warn(f"Asset Manager: Failed to stop audio. Error: {e}")
