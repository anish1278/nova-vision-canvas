import numpy as np
import cv2

def resample_path(points, num_points=100):
    """Resamples a 2D path of points to have exactly num_points, distributed 
    evenly along the cumulative length of the path."""
    pts = np.array(points, dtype=float)
    if len(pts) < 2:
        if len(pts) == 1:
            return np.repeat(pts, num_points, axis=0)
        return np.zeros((num_points, 2))
        
    # Remove consecutive duplicate points to avoid division by zero
    diffs = np.diff(pts, axis=0)
    dists = np.sqrt(np.sum(diffs**2, axis=1))
    valid_idx = np.where(dists > 1e-5)[0]
    
    # Filter points
    filtered_pts = [pts[0]]
    for idx in valid_idx:
        filtered_pts.append(pts[idx + 1])
    pts = np.array(filtered_pts, dtype=float)
    
    if len(pts) < 2:
        return np.repeat(pts[0:1], num_points, axis=0)
        
    # Recalculate distances
    diffs = np.diff(pts, axis=0)
    dists = np.sqrt(np.sum(diffs**2, axis=1))
    cum_dists = np.insert(np.cumsum(dists), 0, 0)
    total_len = cum_dists[-1]
    
    if total_len < 1e-3:
        return np.repeat(pts[0:1], num_points, axis=0)
        
    target_dists = np.linspace(0, total_len, num_points)
    
    new_x = np.interp(target_dists, cum_dists, pts[:, 0])
    new_y = np.interp(target_dists, cum_dists, pts[:, 1])
    
    return np.column_stack((new_x, new_y))

def point_to_segment_distance(p, a, b):
    """Calculates the shortest distance between a point P and a line segment AB."""
    ab = b - a
    ap = p - a
    ab_len_sq = np.sum(ab**2)
    if ab_len_sq < 1e-8:
        return np.linalg.norm(ap)
    t = max(0.0, min(1.0, np.dot(ap, ab) / ab_len_sq))
    projection = a + t * ab
    return np.linalg.norm(p - projection)

class StrokeAnalyzer:
    """Detects geometric shapes (lines, circles, rectangles, triangles) in a drawn path."""
    
    @staticmethod
    def detect_shape(points):
        """Analyzes a list of points and returns a tuple (shape_type, target_points) 
        if it matches a geometric primitive with high confidence, otherwise (None, None)."""
        if len(points) < 15:
            return None, None
            
        pts = np.array(points, dtype=float)
        
        # Calculate path dimensions
        min_coords = np.min(pts, axis=0)
        max_coords = np.max(pts, axis=0)
        dimensions = max_coords - min_coords
        max_dim = max(dimensions[0], dimensions[1])
        if max_dim < 30: # Ignore tiny scribbles
            return None, None
            
        # 1. TEST FOR LINE
        # Check if points are clustered near the straight line connecting start and end
        start_pt = pts[0]
        end_pt = pts[-1]
        line_len = np.linalg.norm(end_pt - start_pt)
        
        if line_len > 20:
            distances = [point_to_segment_distance(p, start_pt, end_pt) for p in pts]
            avg_dist = np.mean(distances)
            # If the average deviation is less than 6% of the line length, it's a line
            if avg_dist / line_len < 0.07:
                target_pts = resample_path([start_pt, end_pt], len(points))
                return "LINE", target_pts
                
        # 2. TEST FOR CIRCLE
        centroid = np.mean(pts, axis=0)
        dists_to_center = np.linalg.norm(pts - centroid, axis=1)
        mean_radius = np.mean(dists_to_center)
        std_radius = np.std(dists_to_center)
        
        if mean_radius > 15:
            coeff_of_variation = std_radius / mean_radius
            # Low variance in distance to centroid indicates a circle
            if coeff_of_variation < 0.12:
                # Generate a circle starting from the angle of the first point
                start_vector = start_pt - centroid
                start_angle = np.arctan2(start_vector[1], start_vector[0])
                
                angles = np.linspace(start_angle, start_angle + 2 * np.pi, len(points))
                circle_pts = np.column_stack((
                    centroid[0] + mean_radius * np.cos(angles),
                    centroid[1] + mean_radius * np.sin(angles)
                ))
                return "CIRCLE", circle_pts

        # Convert to cv2 contour format for remaining polygon tests
        contour = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
        perimeter = cv2.arcLength(contour, False)
        
        if perimeter > 50:
            # 3. TEST FOR TRIANGLE
            # Approximate the contour with a polygon
            approx = cv2.approxPolyDP(contour, 0.04 * perimeter, True)
            if len(approx) == 3:
                vertices = approx.reshape(3, 2).astype(float)
                # Form closed triangle vertices path
                tri_path = np.vstack([vertices, vertices[0]])
                target_pts = resample_path(tri_path, len(points))
                return "TRIANGLE", target_pts
                
            # 4. TEST FOR ROTATED RECTANGLE
            # Find the minimum area bounding box
            rect = cv2.minAreaRect(contour)
            box_corners = cv2.boxPoints(rect)
            box_corners = np.array(box_corners, dtype=float)
            
            # Close the box path
            rect_path = np.vstack([box_corners, box_corners[0]])
            
            # Check deviation from box outline
            distances_to_box = []
            for p in pts:
                min_d = min(point_to_segment_distance(p, rect_path[i], rect_path[i+1]) for i in range(4))
                distances_to_box.append(min_d)
            
            avg_box_dist = np.mean(distances_to_box)
            box_w, box_h = rect[1]
            box_diag = np.sqrt(box_w**2 + box_h**2)
            
            if box_diag > 30 and (avg_box_dist / box_diag) < 0.06:
                # Snap to rectangle path starting at corner closest to the first point
                start_idx = np.argmin(np.linalg.norm(box_corners - start_pt, axis=1))
                ordered_box = np.roll(box_corners, -start_idx, axis=0)
                ordered_box_closed = np.vstack([ordered_box, ordered_box[0]])
                target_pts = resample_path(ordered_box_closed, len(points))
                return "RECTANGLE", target_pts
                
        return None, None

class MorphingShape:
    """Manages the step-by-step morphing animation from a hand-drawn stroke 
    to a corrected geometric shape."""
    
    def __init__(self, original_points, target_points, shape_type, duration_frames=15):
        self.shape_type = shape_type
        self.max_frames = duration_frames
        self.current_frame = 0
        
        # Resample both paths to have identical number of points for 1-to-1 interpolation
        self.num_points = max(len(original_points), 50)
        self.start_pts = resample_path(original_points, self.num_points)
        self.target_pts = resample_path(target_points, self.num_points)
        
        self.completed = False

    def update(self):
        """Advances the morph animation by one frame.
        
        Returns:
            list: List of (x, y) coordinates representing the current morph frame.
        """
        if self.completed:
            return self.target_pts.tolist()
            
        self.current_frame += 1
        t = self.current_frame / self.max_frames
        
        if t >= 1.0:
            t = 1.0
            self.completed = True
            
        # Linearly interpolate between start and target coordinate arrays
        current_pts = (1.0 - t) * self.start_pts + t * self.target_pts
        return current_pts.tolist()
