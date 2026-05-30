import cv2
import threading
import time

class CameraStream:
    """Multithreaded camera stream class that reads frames from webcam on a separate 
    background thread to minimize frame drops and UI latency in Pygame."""
    
    def __init__(self, src=0, width=1280, height=720):
        self.src = src
        self.cap = cv2.VideoCapture(self.src)
        
        # Request desired resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        # Read back actual resolution established by the camera driver
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # If camera could not be opened, log error
        if not self.cap.isOpened():
            print(f"[Error] Camera index {src} could not be opened.")
            self.grabbed = False
            self.frame = None
        else:
            self.grabbed, self.frame = self.cap.read()
            print(f"[System] Camera connected. Resolution: {self.width}x{self.height}")

        self.started = False
        self.read_lock = threading.Lock()
        self.thread = None
        
        # Camera FPS tracker
        self.fps = 0.0
        self.frame_count = 0
        self.fps_start_time = time.time()

    def start(self):
        """Starts the background thread to read frames."""
        if self.started:
            return self
        if not self.cap.isOpened():
            return self
            
        self.started = True
        self.thread = threading.Thread(target=self._update, name="CameraStreamThread")
        self.thread.daemon = True
        self.thread.start()
        return self

    def _update(self):
        """Background thread loop that pulls frames from the device."""
        while self.started:
            grabbed, frame = self.cap.read()
            if not grabbed:
                # Small sleep before retrying on failure
                time.sleep(0.01)
                continue
            
            with self.read_lock:
                self.grabbed = grabbed
                self.frame = frame
            
            # Update camera FPS metrics
            self.frame_count += 1
            elapsed = time.time() - self.fps_start_time
            if elapsed >= 1.0:
                self.fps = self.frame_count / elapsed
                self.frame_count = 0
                self.fps_start_time = time.time()

    def read(self):
        """Returns the latest grabbed frame. Returns a thread-safe copy to prevent corruption."""
        with self.read_lock:
            if self.frame is not None:
                return self.grabbed, self.frame.copy()
            return False, None

    def stop(self):
        """Stops the camera stream thread and releases camera resources."""
        self.started = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        if self.cap is not None:
            self.cap.release()
        print("[System] Camera stream released.")
