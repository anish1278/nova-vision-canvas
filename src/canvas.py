import pygame
import random
import math
import numpy as np

class Stroke:
    """Represents a single continuous drawing stroke on the canvas."""
    
    def __init__(self, color, brush_type, size):
        self.points = []          # List of [x, y] coordinates
        self.color = color        # Base color (R, G, B)
        self.brush_type = brush_type  # "NEON", "LASER", "ENERGY", "PARTICLE"
        self.size = size          # Brush size index
        self.morpher = None       # Active MorphingShape object if AI corrected
        self.shape_label = None   # Text label to display near corrected shapes (e.g. "RECTANGLE")

    def add_point(self, pt):
        """Adds a coordinate to the drawing path."""
        self.points.append(list(pt))

    def update(self):
        """Updates the morphing animation state if active."""
        if self.morpher is not None:
            self.points = self.morpher.update()
            if self.morpher.completed:
                self.shape_label = self.morpher.shape_type
                self.morpher = None

class Canvas:
    """Manages the database of drawing strokes, brush styling, and undo/redo stacks."""
    
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.strokes = []
        self.active_stroke = None
        self.redo_stack = []

    def start_stroke(self, color, brush_type, size):
        """Initializes a new drawing stroke."""
        self.active_stroke = Stroke(color, brush_type, size)
        # Clear redo stack when starting a new action
        self.redo_stack.clear()

    def add_point_to_active(self, pt):
        """Appends a point to the current stroke."""
        if self.active_stroke is not None:
            self.active_stroke.add_point(pt)

    def end_stroke(self, ai_enabled=False):
        """Completes the active stroke and optionally applies AI shape correction."""
        if self.active_stroke is not None:
            if len(self.active_stroke.points) > 10:
                # Run AI shape correction if requested
                if ai_enabled:
                    from src.ai_enhancer import StrokeAnalyzer, MorphingShape
                    shape_type, target_pts = StrokeAnalyzer.detect_shape(self.active_stroke.points)
                    if shape_type is not None:
                        # Setup morphing
                        self.active_stroke.morpher = MorphingShape(
                            self.active_stroke.points, 
                            target_pts, 
                            shape_type, 
                            duration_frames=15
                        )
                self.strokes.append(self.active_stroke)
            self.active_stroke = None

    def undo(self):
        """Undoes the last completed stroke."""
        if self.strokes:
            undone = self.strokes.pop()
            self.redo_stack.append(undone)

    def redo(self):
        """Redoes the last undone stroke."""
        if self.redo_stack:
            redone = self.redo_stack.pop()
            self.strokes.append(redone)

    def clear(self):
        """Clears all strokes on the canvas."""
        self.strokes.clear()
        self.active_stroke = None
        self.redo_stack.clear()

    def draw(self, surface):
        """Renders all strokes (completed and active) onto the target surface."""
        # Use an offscreen black surface for drawing glow effects via additive blending
        glow_surf = pygame.Surface((self.width, self.height))
        glow_surf.fill((0, 0, 0))
        
        # Draw all completed strokes
        for stroke in self.strokes:
            stroke.update()
            self._draw_stroke(glow_surf, stroke)
            
        # Draw the currently drawing active stroke
        if self.active_stroke is not None:
            self._draw_stroke(glow_surf, self.active_stroke)
            
        # Blit the glow surface additively onto the main frame
        surface.blit(glow_surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_stroke(self, surf, stroke):
        """Draws a single stroke onto the provided surface based on its brush type."""
        pts = stroke.points
        if len(pts) < 2:
            return

        color = stroke.color
        base_w = stroke.size

        # 1. NEON BRUSH
        if stroke.brush_type == "NEON":
            # Glow layers: wide faint glow, medium glow, thin intense core
            for i in range(len(pts) - 1):
                p1, p2 = pts[i], pts[i+1]
                # Outer wide glow (low alpha)
                pygame.draw.line(surf, [int(c * 0.15) for c in color], p1, p2, base_w * 4)
                # Middle glow (medium alpha)
                pygame.draw.line(surf, [int(c * 0.45) for c in color], p1, p2, base_w * 2)
                # Inner hot core (solid white or bright tint)
                pygame.draw.line(surf, (240, 250, 255), p1, p2, max(2, base_w // 2))

        # 2. LASER BRUSH
        elif stroke.brush_type == "LASER":
            for i in range(len(pts) - 1):
                p1, p2 = pts[i], pts[i+1]
                # Neon core line
                pygame.draw.line(surf, color, p1, p2, base_w)
                pygame.draw.line(surf, (255, 255, 255), p1, p2, max(1, base_w // 3))
                
                # Random side discharge arcs
                if random.random() < 0.25:
                    dx = p2[0] - p1[0]
                    dy = p2[1] - p1[1]
                    length = math.sqrt(dx**2 + dy**2)
                    if length > 5:
                        # Find perpendicular unit vector
                        px, py = -dy / length, dx / length
                        offset = random.randint(-15, 15)
                        mid = [(p1[0]+p2[0])/2 + px*offset, (p1[1]+p2[1])/2 + py*offset]
                        # Draw electric sparks
                        pygame.draw.lines(surf, (200, 230, 255), False, [p1, mid, p2], 1)

        # 3. ENERGY BRUSH
        elif stroke.brush_type == "ENERGY":
            # Lightning/plasma arc effect
            for i in range(len(pts) - 1):
                p1, p2 = pts[i], pts[i+1]
                dx = p2[0] - p1[0]
                dy = p2[1] - p1[1]
                length = math.sqrt(dx**2 + dy**2)
                
                if length > 12:
                    # Subdivide the segment to inject electric jitter
                    px, py = -dy / length, dx / length
                    
                    # Compute two intermediate points with random perpendicular offsets
                    offset1 = random.uniform(-base_w * 1.5, base_w * 1.5)
                    offset2 = random.uniform(-base_w * 1.5, base_w * 1.5)
                    
                    m1 = [p1[0] + dx * 0.33 + px * offset1, p1[1] + dy * 0.33 + py * offset1]
                    m2 = [p1[0] + dx * 0.66 + px * offset2, p1[1] + dy * 0.66 + py * offset2]
                    
                    # Draw jagged path
                    pygame.draw.lines(surf, color, False, [p1, m1, m2, p2], base_w)
                    pygame.draw.lines(surf, (255, 255, 255), False, [p1, m1, m2, p2], max(1, base_w // 3))
                else:
                    pygame.draw.line(surf, color, p1, p2, base_w)

        # 4. PARTICLE BRUSH
        elif stroke.brush_type == "PARTICLE":
            # Draw concentric circular energy nodes along the path
            for p in pts:
                # Draw overlapping concentric circles to create a soft ball of energy
                pygame.draw.circle(surf, [int(c * 0.2) for c in color], p, base_w * 2)
                pygame.draw.circle(surf, [int(c * 0.5) for c in color], p, base_w)
                pygame.draw.circle(surf, (255, 255, 255), p, max(1, base_w // 2))
