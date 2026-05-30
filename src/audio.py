import os
import math
import struct
import wave
import urllib.request
import pygame

class ResourceManager:
    """Manages system assets including font downloading and sci-fi audio synthesis."""
    
    FONT_URL = "https://fonts.gstatic.com/s/orbitron/v25/yV08055VxGEW2563T1tXeG4zB1i2.ttf" # Orbitron Medium
    SAMPLE_RATE = 22050  # Hz
    
    def __init__(self, base_dir=None):
        if base_dir is None:
            # Default to the directory main.py is in
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.base_dir = base_dir
        self.assets_dir = os.path.join(base_dir, "assets")
        self.sounds_dir = os.path.join(self.assets_dir, "sounds")
        self.fonts_dir = os.path.join(self.assets_dir, "fonts")
        self.font_path = os.path.join(self.fonts_dir, "Orbitron-Medium.ttf")
        
        self.sounds = {}
        self.audio_initialized = False

    def initialize_resources(self):
        """Prepare folder structure, fetch font, and generate synthesized sounds."""
        # Create directories
        os.makedirs(self.sounds_dir, exist_ok=True)
        os.makedirs(self.fonts_dir, exist_ok=True)
        
        # Download Font
        self._ensure_font()
        
        # Generate Wave Files
        self._ensure_sounds()
        
        # Initialize Pygame Mixer and load sounds
        self._init_mixer()

    def _ensure_font(self):
        """Ensures the Orbitron TTF font is available; downloads it if missing."""
        if not os.path.exists(self.font_path):
            print("[System] Fetching Orbitron holographic font...")
            try:
                # Add headers to avoid blocking
                req = urllib.request.Request(
                    self.FONT_URL, 
                    headers={'User-Agent': 'Mozilla/5.0'}
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    with open(self.font_path, 'wb') as out_file:
                        out_file.write(response.read())
                print("[System] Font downloaded successfully.")
            except Exception as e:
                print(f"[Warning] Could not download Orbitron font: {e}. Will fall back to system font.")

    def _ensure_sounds(self):
        """Ensures synthesized sci-fi sounds are present; synthesizes them if not."""
        sound_configs = {
            "hover.wav": (0.05, self._synth_hover),
            "click.wav": (0.08, self._synth_click),
            "clear.wav": (0.35, self._synth_clear),
            "save.wav": (0.45, self._synth_save),
            "menu_toggle.wav": (0.20, self._synth_menu_toggle)
        }
        
        for filename, (duration, synth_func) in sound_configs.items():
            path = os.path.join(self.sounds_dir, filename)
            if not os.path.exists(path):
                print(f"[System] Synthesizing audio effect: {filename}...")
                try:
                    self._generate_wav(path, duration, synth_func)
                except Exception as e:
                    print(f"[Error] Failed synthesizing {filename}: {e}")

    def _generate_wav(self, filepath, duration, wave_func):
        """Generates a mono 16-bit PCM WAV file based on a math formula."""
        num_samples = int(duration * self.SAMPLE_RATE)
        with wave.open(filepath, 'w') as wav_file:
            # channels=1, sample_width=2 (16-bit), framerate=SAMPLE_RATE
            wav_file.setparams((1, 2, self.SAMPLE_RATE, num_samples, 'NONE', 'not compressed'))
            for i in range(num_samples):
                t = i / self.SAMPLE_RATE
                val = wave_func(t, duration)
                # Clip value between -1.0 and 1.0 to prevent audio clipping
                val = max(-1.0, min(1.0, val))
                int_val = int(val * 32767)
                wav_file.writeframes(struct.pack('<h', int_val))

    # Sound Wave Synthesis Algorithms
    def _synth_hover(self, t, duration):
        # Soft sine wave beep at 1200Hz with exponential decay
        freq = 1200
        amp = 0.25 * math.sin(2 * math.pi * freq * t)
        fade = math.exp(-90 * t)
        return amp * fade

    def _synth_click(self, t, duration):
        # High-tech click sweep 1000Hz -> 2000Hz with sharp decay
        freq = 1000 + 1000 * (t / duration)
        amp = 0.4 * math.sin(2 * math.pi * freq * t)
        fade = (1.0 - t / duration) ** 2
        return amp * fade

    def _synth_clear(self, t, duration):
        # Deep energy purge sweep 500Hz -> 60Hz
        freq = 500 - 440 * (t / duration)
        amp = 0.5 * math.sin(2 * math.pi * freq * t)
        # Add a light sub-harmonic for tech thickness
        amp += 0.2 * math.sin(2 * math.pi * (freq / 2.0) * t)
        fade = math.cos((t / duration) * math.pi / 2.0)
        return amp * fade

    def _synth_save(self, t, duration):
        # Ascending chord notes (C5 -> E5 -> G5 -> C6)
        freqs = [523.25, 659.25, 783.99, 1046.50]
        # Arpeggiate based on time
        note_index = min(int((t / duration) * len(freqs)), len(freqs) - 1)
        active_freq = freqs[note_index]
        
        # Base note
        amp = 0.3 * math.sin(2 * math.pi * active_freq * t)
        # Keep previous notes ringing slightly if they've been triggered
        for i in range(note_index):
            delay = i * (duration / len(freqs))
            amp += 0.1 * math.sin(2 * math.pi * freqs[i] * (t - delay)) * math.exp(-15 * (t - delay))
            
        fade = 1.0 - (t / duration)
        return amp * fade

    def _synth_menu_toggle(self, t, duration):
        # Sweeps up to 1200Hz, then sweeps down to 600Hz
        mid = duration / 2.0
        if t < mid:
            freq = 600 + 600 * (t / mid)
        else:
            freq = 1200 - 600 * ((t - mid) / mid)
            
        amp = 0.35 * math.sin(2 * math.pi * freq * t)
        fade = math.sin((t / duration) * math.pi) # bell curve window
        return amp * fade

    def _init_mixer(self):
        """Initializes Pygame audio mixer and pre-loads synthesized sounds."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.SAMPLE_RATE, size=-16, channels=1, buffer=512)
            
            # Load sounds
            for filename in os.listdir(self.sounds_dir):
                if filename.endswith(".wav"):
                    name = os.path.splitext(filename)[0]
                    full_path = os.path.join(self.sounds_dir, filename)
                    self.sounds[name] = pygame.mixer.Sound(full_path)
            
            self.audio_initialized = True
            print("[System] Audio mixer initialized and sounds loaded.")
        except Exception as e:
            print(f"[Warning] Failed to initialize pygame mixer: {e}. Audio is disabled.")

    def play_sound(self, name):
        """Plays the loaded sound by its base name (e.g. 'click', 'hover')."""
        if self.audio_initialized and name in self.sounds:
            # Use channel playback to avoid cutoffs
            self.sounds[name].play()

    def get_font(self, size):
        """Returns the Orbitron font of the requested size, falling back to a default system font."""
        if os.path.exists(self.font_path):
            try:
                return pygame.font.Font(self.font_path, size)
            except Exception:
                pass
        # Fallbacks
        for name in ["orbitron", "consolas", "couriernew", "monospace"]:
            try:
                return pygame.font.SysFont(name, size)
            except Exception:
                pass
        return pygame.font.Font(None, size)
