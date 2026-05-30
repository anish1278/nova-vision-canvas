import sys
import os
import math
import numpy as np

# Adjust path to import from src
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ai_enhancer import StrokeAnalyzer

def generate_noisy_line(p1, p2, num_points=50, noise_scale=2.0):
    """Generates a line segment with random noise."""
    t = np.linspace(0, 1, num_points)
    x = p1[0] + t * (p2[0] - p1[0]) + np.random.uniform(-noise_scale, noise_scale, num_points)
    y = p1[1] + t * (p2[1] - p1[1]) + np.random.uniform(-noise_scale, noise_scale, num_points)
    return np.column_stack((x, y)).tolist()

def generate_noisy_circle(center, radius, num_points=80, noise_scale=1.5):
    """Generates circle points with random noise."""
    angles = np.linspace(0, 2 * math.pi, num_points)
    x = center[0] + radius * np.cos(angles) + np.random.uniform(-noise_scale, noise_scale, num_points)
    y = center[1] + radius * np.sin(angles) + np.random.uniform(-noise_scale, noise_scale, num_points)
    return np.column_stack((x, y)).tolist()

def generate_noisy_rectangle(x, y, w, h, num_points=100, noise_scale=2.0):
    """Generates rectangle points with random noise."""
    side_pts = num_points // 4
    pts = []
    
    # Top edge
    for px in np.linspace(x, x+w, side_pts):
        pts.append([px, y])
    # Right edge
    for py in np.linspace(y, y+h, side_pts):
        pts.append([x+w, py])
    # Bottom edge
    for px in np.linspace(x+w, x, side_pts):
        pts.append([px, y+h])
    # Left edge
    for py in np.linspace(y+h, y, side_pts):
        pts.append([x, py])
        
    pts = np.array(pts, dtype=float)
    # Add noise
    noise = np.random.uniform(-noise_scale, noise_scale, pts.shape)
    pts += noise
    return pts.tolist()

def test_line_detection():
    print("Testing Line Detection...")
    p1 = (50.0, 50.0)
    p2 = (450.0, 450.0)
    # Generate noisy points
    line_pts = generate_noisy_line(p1, p2, num_points=60, noise_scale=3.0)
    
    shape_type, corrected = StrokeAnalyzer.detect_shape(line_pts)
    print(f"Detected: {shape_type}")
    assert shape_type == "LINE", f"Expected LINE, got {shape_type}"
    assert len(corrected) == len(line_pts), "Corrected length mismatch"
    print("Line Detection Test Passed!\n")

def test_circle_detection():
    print("Testing Circle Detection...")
    center = (300.0, 300.0)
    radius = 120.0
    circle_pts = generate_noisy_circle(center, radius, num_points=80, noise_scale=4.0)
    
    shape_type, corrected = StrokeAnalyzer.detect_shape(circle_pts)
    print(f"Detected: {shape_type}")
    assert shape_type == "CIRCLE", f"Expected CIRCLE, got {shape_type}"
    assert len(corrected) == len(circle_pts), "Corrected length mismatch"
    print("Circle Detection Test Passed!\n")

def test_rectangle_detection():
    print("Testing Rectangle Detection...")
    # OpenCv box fittings need some variance and size
    rect_pts = generate_noisy_rectangle(100.0, 100.0, 300.0, 200.0, num_points=100, noise_scale=4.0)
    
    shape_type, corrected = StrokeAnalyzer.detect_shape(rect_pts)
    print(f"Detected: {shape_type}")
    assert shape_type == "RECTANGLE", f"Expected RECTANGLE, got {shape_type}"
    assert len(corrected) == len(rect_pts), "Corrected length mismatch"
    print("Rectangle Detection Test Passed!\n")

if __name__ == "__main__":
    print("==================================================")
    print("Running NOVA Vision Canvas AI Shape Detector Tests")
    print("==================================================")
    try:
        test_line_detection()
        test_circle_detection()
        test_rectangle_detection()
        print("ALL GEOMETRIC AI TESTS PASSED SUCCESSFULLY!")
        sys.exit(0)
    except AssertionError as e:
        print(f"Test failure: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error occurred during testing: {e}")
        sys.exit(1)
