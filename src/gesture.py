import numpy as np

class GestureRecognizer:
    """Analyzes hand landmarks to detect specific gestures: Cursor, Draw, Erase, 
    Save, Clear, and Menu. Implements scale-independent thresholding and gesture smoothing."""
    
    def __init__(self, history_len=5):
        self.history_len = history_len
        # History of detected gesture strings to smooth transitions
        # Key: handedness ("Left", "Right") -> list of gesture names
        self.history = {}

    def _get_distance(self, p1, p2):
        """Returns Euclidean distance between two points."""
        return np.linalg.norm(np.array(p1) - np.array(p2))

    def detect_gesture(self, landmarks, handedness):
        """Identifies the active gesture for a hand.
        
        Args:
            landmarks: np.ndarray of shape (21, 2) representing smoothed pixel coordinates.
            handedness: 'Left' or 'Right' string.
            
        Returns:
            str: Name of the detected gesture. One of:
                 "CURSOR", "DRAW", "ERASE", "SAVE", "CLEAR", "MENU", "NONE"
        """
        # Reference palm size (distance from Wrist[0] to Middle Knuckle[9])
        palm_size = self._get_distance(landmarks[0], landmarks[9])
        if palm_size < 1.0:
            palm_size = 1.0
            
        # Determine status of four main fingers (Index, Middle, Ring, Pinky)
        # Check if tip is extended away from wrist relative to PIP joint, and is higher than PIP
        index_open = self._get_distance(landmarks[0], landmarks[8]) > self._get_distance(landmarks[0], landmarks[6]) + 0.1 * palm_size and landmarks[8][1] < landmarks[6][1]
        middle_open = self._get_distance(landmarks[0], landmarks[12]) > self._get_distance(landmarks[0], landmarks[10]) + 0.1 * palm_size and landmarks[12][1] < landmarks[10][1]
        ring_open = self._get_distance(landmarks[0], landmarks[16]) > self._get_distance(landmarks[0], landmarks[14]) + 0.1 * palm_size and landmarks[16][1] < landmarks[14][1]
        pinky_open = self._get_distance(landmarks[0], landmarks[20]) > self._get_distance(landmarks[0], landmarks[18]) + 0.1 * palm_size and landmarks[20][1] < landmarks[18][1]
        
        # Thumb is extended if it's far from the index finger knuckle (5)
        thumb_open = self._get_distance(landmarks[4], landmarks[5]) > 0.40 * palm_size
        
        # Check pinch distance (Thumb Tip[4] and Index Tip[8])
        pinch_dist = self._get_distance(landmarks[4], landmarks[8])
        is_pinching = pinch_dist < 0.12 * palm_size
        
        # Classify gesture based on combinations of finger states
        raw_gesture = "NONE"
        
        # 1. Menu Gesture: OK sign (Thumb & Index touch, others extended)
        if is_pinching and middle_open and ring_open and pinky_open:
            raw_gesture = "MENU"
            
        # 2. Erase Gesture: Pinch (Thumb & Index touch, others folded)
        elif is_pinching and not middle_open and not ring_open and not pinky_open:
            raw_gesture = "ERASE"
            
        # 3. Clear Canvas: Open Palm (All 5 open)
        elif thumb_open and index_open and middle_open and ring_open and pinky_open:
            raw_gesture = "CLEAR"
            
        # 4. Save Artwork: Thumbs Up (Thumb open, others folded)
        elif thumb_open and not index_open and not middle_open and not ring_open and not pinky_open:
            # Also verify thumb tip is higher than thumb knuckle
            if landmarks[4][1] < landmarks[2][1]:
                raw_gesture = "SAVE"
                
        # 5. Draw Mode: Two fingers (Index & Middle open, others folded)
        elif index_open and middle_open and not ring_open and not pinky_open:
            raw_gesture = "DRAW"
            
        # 6. Cursor Mode: One finger (Index open, others folded)
        elif index_open and not middle_open and not ring_open and not pinky_open:
            raw_gesture = "CURSOR"
            
        # Smooth gesture detection using a rolling history buffer
        if handedness not in self.history:
            self.history[handedness] = []
            
        self.history[handedness].append(raw_gesture)
        if len(self.history[handedness]) > self.history_len:
            self.history[handedness].pop(0)
            
        # Return the majority vote from history to filter spurious spikes
        most_common = max(set(self.history[handedness]), key=self.history[handedness].count)
        return most_common

    def clear_history(self, handedness):
        """Clears the history buffer for a specific hand when it leaves the frame."""
        if handedness in self.history:
            del self.history[handedness]
