import cv2
import mediapipe as mp

mp_hands = mp.solutions.hands
import numpy as np

class HandTracker:
    """Wraps MediaPipe Hands to detect hand landmarks and smooth coordinate streams 
    using Exponential Moving Average (EMA) to eliminate hand jitter."""
    
    def __init__(self, max_hands=2, min_detection_confidence=0.7, min_tracking_confidence=0.7, smooth_alpha=0.25):
        self.mp_hands = mp_hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=max_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self.smooth_alpha = smooth_alpha
        
        # History of smoothed landmarks for left and right hands separately
        # Maps handedness ("Left", "Right") -> np.ndarray of shape (21, 2)
        self.prev_smoothed = {}

    def process_frame(self, frame, win_width, win_height):
        """Processes an image frame, detects hand landmarks, scales them to the window 
        dimensions, applies coordinate smoothing, and returns formatted data.
        
        Args:
            frame: OpenCV image frame (BGR format).
            win_width: Width of the target Pygame display window.
            win_height: Height of the target Pygame display window.
            
        Returns:
            list: List of dictionaries, each containing:
                "type": 'Left' or 'Right'
                "score": Confidence score (0.0 to 1.0)
                "raw": np.array of raw coordinates (21, 2)
                "smoothed": np.array of smoothed coordinates (21, 2)
                "landmarks": Raw MediaPipe landmark structure
        """
        # Convert BGR frame from OpenCV to RGB for MediaPipe
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(img_rgb)
        
        hands_data = []
        
        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                # Handedness label: 'Left' or 'Right' (from the camera's perspective)
                hand_type = handedness.classification[0].label
                score = handedness.classification[0].score
                
                # Convert raw normalized coordinates to window pixel space
                raw_coords = []
                for lm in hand_landmarks.landmark:
                    px_x = int(lm.x * win_width)
                    px_y = int(lm.y * win_height)
                    raw_coords.append([px_x, px_y])
                    
                raw_coords = np.array(raw_coords, dtype=float)
                
                # Apply Exponential Moving Average (EMA) to smooth out micro-shaking
                if hand_type in self.prev_smoothed:
                    smoothed = (self.smooth_alpha * raw_coords) + ((1.0 - self.smooth_alpha) * self.prev_smoothed[hand_type])
                else:
                    smoothed = raw_coords
                
                # Update history
                self.prev_smoothed[hand_type] = smoothed.copy()
                
                hands_data.append({
                    "type": hand_type,
                    "score": score,
                    "raw": raw_coords.astype(int),
                    "smoothed": smoothed.astype(int),
                    "landmarks": hand_landmarks
                })
                
        # Clean up smoothing history for hands that have left the screen
        active_types = [h["type"] for h in hands_data]
        for hand_type in list(self.prev_smoothed.keys()):
            if hand_type not in active_types:
                del self.prev_smoothed[hand_type]
                
        return hands_data

    def close(self):
        """Releases MediaPipe resources."""
        self.hands.close()
