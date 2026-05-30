import pygame
import math
import random
import numpy as np

class Particle:
    """A single visual particle emitted from a brush or menu click."""
    
    def __init__(self, x, y, vx, vy, color, size, lifetime, gravity=0.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = list(color)
        self.size = size
        self.max_life = lifetime
        self.life = lifetime
        self.gravity = gravity

    def update(self):
        """Advances particle physics. Returns True if particle is still alive."""
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        # Apply air resistance / damping
        self.vx *= 0.96
        self.vy *= 0.96
        self.life -= 1
        return self.life > 0

    def draw(self, surface):
        """Draws the particle onto the surface. Opacity is simulated using color scaling 
        to ensure compatibility and speed in additive rendering."""
        if self.life <= 0:
            return
        
        ratio = self.life / self.max_life
        fade_color = [int(c * ratio) for c in self.color]
        sz = max(1, int(self.size * ratio))
        pygame.draw.circle(surface, fade_color, (int(self.x), int(self.y)), sz)

class GridRipple:
    """An expanding elastic wave that warps the background grid."""
    
    def __init__(self, x, y, max_radius=300, speed=10, strength=35):
        self.x = x
        self.y = y
        self.radius = 0
        self.max_radius = max_radius
        self.speed = speed
        self.strength = strength
        self.completed = False

    def update(self):
        """Expands the ripple. Returns True if active, False if fully decayed."""
        self.radius += self.speed
        if self.radius >= self.max_radius:
            self.completed = True
        return not self.completed

class ParticleSystem:
    """Manages spawning, updating, and drawing particles."""
    
    def __init__(self):
        self.particles = []

    def spawn_sparkle(self, x, y, color):
        """Spawns a drawing trail sparkle particle drifting upwards."""
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.0, 3.5)
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed - 1.0  # Float upwards
        size = random.uniform(2, 5)
        life = random.randint(15, 30)
        self.particles.append(Particle(x, y, vx, vy, color, size, life, gravity=-0.02))

    def spawn_explosion(self, x, y, color, count=25):
        """Spawns an explosive burst of particles in all directions."""
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2.5, 8.0)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            size = random.uniform(3, 7)
            life = random.randint(20, 45)
            self.particles.append(Particle(x, y, vx, vy, color, size, life, gravity=0.08))

    def update(self):
        """Updates all particles and cleans up dead ones."""
        self.particles = [p for p in self.particles if p.update()]

    def draw(self, surface):
        """Draws all particles to the surface."""
        for p in self.particles:
            p.draw(surface)

class SciFiGrid:
    """Renders a digital coordinate grid that warps elastically under cursor grid ripples."""
    
    def __init__(self, width, height, cell_size=40):
        self.width = width
        self.height = height
        self.cell_size = cell_size
        
        # Build grid vertex mesh
        self.cols = (width // cell_size) + 1
        self.rows = (height // cell_size) + 1
        
        # Grid line colors
        self.grid_color = (0, 70, 90)  # Dark cyber cyan
        
        # Active ripples list
        self.ripples = []

    def add_ripple(self, x, y, max_radius=250, speed=8, strength=30):
        """Spawns a grid-warping ripple."""
        self.ripples.append(GridRipple(x, y, max_radius, speed, strength))

    def update(self):
        """Updates ripple states."""
        self.ripples = [r for r in self.ripples if r.update()]

    def draw(self, surface):
        """Draws the distorted grid onto the target surface."""
        if not self.ripples:
            # Optimize: Draw static grid directly if there are no ripples
            for col in range(self.cols):
                x = col * self.cell_size
                pygame.draw.line(surface, self.grid_color, (x, 0), (x, self.height), 1)
            for row in range(self.rows):
                y = row * self.cell_size
                pygame.draw.line(surface, self.grid_color, (0, y), (self.width, y), 1)
            return

        # Distort grid points array
        distorted_points = np.zeros((self.cols, self.rows, 2))
        
        for col in range(self.cols):
            for row in range(self.rows):
                x = col * self.cell_size
                y = row * self.cell_size
                
                dx, dy = 0.0, 0.0
                for r in self.ripples:
                    vx = x - r.x
                    vy = y - r.y
                    dist = math.sqrt(vx**2 + vy**2)
                    
                    # If point is near the ripple wave front, apply displacement
                    wave_width = 80.0
                    if abs(dist - r.radius) < wave_width:
                        # Cosine wave envelope for smooth elastic distortion
                        dist_diff = dist - r.radius
                        factor = r.strength * math.cos((dist_diff / wave_width) * (math.pi / 2.0))
                        # Fade out as ripple expands
                        fade = 1.0 - (r.radius / r.max_radius)
                        total_displacement = factor * fade
                        
                        if dist > 0:
                            dx += (vx / dist) * total_displacement
                            dy += (vy / dist) * total_displacement
                
                distorted_points[col, row] = [x + dx, y + dy]
                
        # Draw distorted grid lines
        for col in range(self.cols):
            pts = [distorted_points[col, row] for row in range(self.rows)]
            pygame.draw.lines(surface, self.grid_color, False, pts, 1)
            
        for row in range(self.rows):
            pts = [distorted_points[col, row] for col in range(self.cols)]
            pygame.draw.lines(surface, self.grid_color, False, pts, 1)

class CursorRing:
    """Renders futuristic rotating HUD rings and selection meters around the active hand cursor."""
    
    def __init__(self):
        self.angle1 = 0.0
        self.angle2 = 0.0

    def update(self):
        """Updates rotation angles."""
        self.angle1 += 2.0  # Degrees per frame
        self.angle2 -= 3.5

    def draw(self, surface, x, y, mode, dwell_ratio=0.0):
        """Draws concentric HUD circles at cursor position.
        
        Args:
            surface: Target Pygame surface.
            x, y: Cursor coordinates.
            mode: "CURSOR", "DRAW", "ERASE", "MENU", "NONE"
            dwell_ratio: Hover-click progress (0.0 to 1.0).
        """
        # Determine colors based on active mode
        if mode == "DRAW":
            color = (255, 0, 150)       # Magenta
            radius = 18
        elif mode == "ERASE":
            color = (255, 30, 30)       # Laser Red
            radius = 28
        elif mode == "MENU":
            color = (0, 255, 100)       # Green
            radius = 24
        else: # CURSOR or NONE
            color = (0, 240, 255)       # Cyber Cyan
            radius = 22
            
        # Draw center crosshair
        pygame.draw.line(surface, color, (x - 6, y), (x + 6, y), 1)
        pygame.draw.line(surface, color, (x, y - 6), (x, y + 6), 1)
        
        # Outer rotating dashed/dotted ring
        num_dashes = 8
        dash_len = 20  # degrees
        for i in range(num_dashes):
            start_deg = self.angle1 + i * (360 // num_dashes)
            start_rad = math.radians(start_deg)
            end_rad = math.radians(start_deg + dash_len)
            
            p1 = (x + radius * math.cos(start_rad), y + radius * math.sin(start_rad))
            p2 = (x + radius * math.cos(end_rad), y + radius * math.sin(end_rad))
            pygame.draw.line(surface, color, p1, p2, 2)
            
        # Outer concentric circle
        pygame.draw.circle(surface, [int(c * 0.3) for c in color], (x, y), radius + 6, 1)
        
        # Draw hover progress arc if hovering over a menu item
        if dwell_ratio > 0.0:
            dwell_ratio = min(1.0, max(0.0, dwell_ratio))
            # Draw a thick green bounding meter
            sweep_angle = int(dwell_ratio * 360)
            rect = pygame.Rect(x - radius - 10, y - radius - 10, (radius + 10) * 2, (radius + 10) * 2)
            # In Pygame, draw.arc takes angles in radians, starting at 0 (east) and rotating counter-clockwise
            # We want the sweep to start at top (north, -90 degrees or -pi/2 radians) and sweep clockwise
            # So start = -pi/2, end = -pi/2 + sweep_angle_in_radians (going clockwise means subtracting or adding correctly)
            # Let's draw it:
            start_rad = -math.pi / 2
            end_rad = start_rad + math.radians(sweep_angle)
            if sweep_angle > 1:
                pygame.draw.arc(surface, (0, 255, 120), rect, start_rad, end_rad, 4)
