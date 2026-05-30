import pygame
import time

class UIButton:
    """A futuristic holographic UI button with hover states and active styling."""
    
    def __init__(self, rect, label, action_type, action_value, color=None):
        self.rect = pygame.Rect(rect)  # Relative coordinates inside the menu
        self.label = label
        self.action_type = action_type  # "color", "brush", "control", "size"
        self.action_value = action_value  # Target value (e.g. (255, 0, 0), "NEON", "CLEAR")
        self.color = color if color else (0, 240, 255)
        self.is_hovered = False
        self.is_active = False

    def draw(self, surface, font, menu_x, menu_y):
        """Draws the button onto the menu surface with sci-fi bracket borders."""
        # Calculate absolute position on the display surface
        abs_rect = self.rect.move(menu_x, menu_y)
        
        # Border and fill colors
        alpha_surf = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
        
        if self.is_active:
            # Active selected state: solid glowing fill, dark text
            bg_color = (self.color[0], self.color[1], self.color[2], 180)
            border_color = self.color
            text_color = (10, 15, 25)
        elif self.is_hovered:
            # Hovered state: faint glow fill, glowing border, glowing text
            bg_color = (self.color[0], self.color[1], self.color[2], 80)
            border_color = self.color
            text_color = self.color
        else:
            # Idle state: transparent background, dim cyan/color border
            bg_color = (0, 0, 0, 40)
            border_color = [int(c * 0.5) for c in self.color]
            text_color = [int(c * 0.7) for c in self.color]
            
        # Draw background and border
        pygame.draw.rect(alpha_surf, bg_color, (0, 0, self.rect.width, self.rect.height))
        pygame.draw.rect(alpha_surf, border_color, (0, 0, self.rect.width, self.rect.height), 1)
        
        # If hovered, draw futuristic corner notches
        if self.is_hovered or self.is_active:
            notch_len = 6
            # Top-Left
            pygame.draw.line(alpha_surf, (255, 255, 255), (0, 0), (notch_len, 0), 2)
            pygame.draw.line(alpha_surf, (255, 255, 255), (0, 0), (0, notch_len), 2)
            # Bottom-Right
            pygame.draw.line(alpha_surf, (255, 255, 255), (self.rect.width-1, self.rect.height-1), (self.rect.width-1-notch_len, self.rect.height-1), 2)
            pygame.draw.line(alpha_surf, (255, 255, 255), (self.rect.width-1, self.rect.height-1), (self.rect.width-1, self.rect.height-1-notch_len), 2)

        surface.blit(alpha_surf, abs_rect.topleft)
        
        # Render text centering it on the button
        txt_surf = font.render(str(self.label), True, text_color)
        txt_rect = txt_surf.get_rect(center=abs_rect.center)
        surface.blit(txt_surf, txt_rect.topleft)

class HolographicMenu:
    """A floating menu panel that tracks the user's hand and processes hover-dwell clicks."""
    
    def __init__(self, win_width, win_height, resource_manager):
        self.win_width = win_width
        self.win_height = win_height
        self.rm = resource_manager
        
        # Dimensions
        self.width = 340
        self.height = 250
        
        # Coordinates
        self.x = win_width // 2 - self.width // 2
        self.y = win_height // 2 - self.height // 2
        self.visible = False
        
        # Hover click metrics
        self.hovered_btn = None
        self.hover_frames = 0
        self.dwell_target = 60  # 1.0 second at 60 FPS
        self.click_cooldown = 0
        
        # Font caching
        self.font = self.rm.get_font(12)
        self.title_font = self.rm.get_font(14)
        
        self.buttons = []
        self._setup_buttons()

    def _setup_buttons(self):
        """Builds the button grid inside the menu."""
        # Row 1: Brush styles (y = 45, h = 35)
        brushes = [("NEON", "NEON"), ("LASER", "LASER"), ("ENERGY", "ENERGY"), ("PARTICLE", "PARTICLE")]
        for idx, (lbl, val) in enumerate(brushes):
            rect = (15 + idx * 78, 45, 74, 35)
            self.buttons.append(UIButton(rect, lbl, "brush", val))
            
        # Row 2: Color options (y = 95, h = 35)
        colors = [
            ("CYAN", (0, 240, 255)),
            ("MAGENTA", (255, 0, 180)),
            ("GREEN", (0, 255, 100)),
            ("YELLOW", (255, 220, 0)),
            ("RED", (255, 30, 30))
        ]
        for idx, (lbl, val) in enumerate(colors):
            rect = (15 + idx * 62, 95, 58, 35)
            self.buttons.append(UIButton(rect, lbl, "color", val, color=val))
            
        # Row 3: Action controls & AI switch (y = 145, h = 35)
        self.buttons.append(UIButton((15, 145, 95, 35), "UNDO", "control", "UNDO"))
        self.buttons.append(UIButton((120, 145, 100, 35), "AI: ACTIVE", "control", "AI"))
        self.buttons.append(UIButton((230, 145, 95, 35), "CLEAR", "control", "CLEAR"))
        
        # Row 4: Size options (y = 195, h = 35)
        self.buttons.append(UIButton((15, 195, 148, 35), "SIZE -", "size", -2))
        self.buttons.append(UIButton((177, 195, 148, 35), "SIZE +", "size", 2))

    def update_position(self, hand_x, hand_y):
        """Glides the menu towards the hand position with elastic smoothing."""
        # Target position is offset to prevent covering the user's hand
        # Offset to the right if hand is on left side, and vice versa
        offset_x = 100 if hand_x < self.win_width / 2 else -self.width - 100
        target_x = min(max(hand_x + offset_x, 20), self.win_width - self.width - 20)
        target_y = min(max(hand_y - self.height // 2, 20), self.win_height - self.height - 20)
        
        if not self.visible:
            # Snap position instantly on opening to avoid flying across screen
            self.x = target_x
            self.y = target_y
            self.visible = True
            self.rm.play_sound("menu_toggle")
        else:
            # Smooth spring-like slide
            self.x += 0.18 * (target_x - self.x)
            self.y += 0.18 * (target_y - self.y)

    def process_hover(self, cursor_x, cursor_y, canvas, hud):
        """Calculates collision between cursor point and buttons, handling dwell timer."""
        if self.click_cooldown > 0:
            self.click_cooldown -= 1
            return 0.0

        current_hovered = None
        for btn in self.buttons:
            # Shift button relative rect to absolute screen coordinates
            abs_rect = btn.rect.move(self.x, self.y)
            if abs_rect.collidepoint(cursor_x, cursor_y):
                current_hovered = btn
                break
                
        # Handle hover state change
        if current_hovered != self.hovered_btn:
            if current_hovered is not None:
                self.rm.play_sound("hover")  # Soft hover tick
            self.hovered_btn = current_hovered
            self.hover_frames = 0
            
        if self.hovered_btn is not None:
            btn = self.hovered_btn
            btn.is_hovered = True
            
            # Draw others as not hovered
            for b in self.buttons:
                if b != btn:
                    b.is_hovered = False
                    
            self.hover_frames += 1
            
            # Check for click activation
            if self.hover_frames >= self.dwell_target:
                # Trigger action!
                self._trigger_action(btn, canvas, hud)
                self.click_cooldown = 15  # Cooldown frames to prevent double clicks
                self.hovered_btn = None
                self.hover_frames = 0
                return 0.0
                
            return self.hover_frames / self.dwell_target
        else:
            # Reset hover states
            for b in self.buttons:
                b.is_hovered = False
            return 0.0

    def _trigger_action(self, btn, canvas, hud):
        """Fires the associated command for a clicked menu button."""
        self.rm.play_sound("click")
        hud.add_log(f"CMD ACCEPTED: SET {btn.action_type.upper()} -> {btn.action_value}")
        
        # Color command
        if btn.action_type == "color":
            hud.active_color = btn.action_value
            
        # Brush command
        elif btn.action_type == "brush":
            hud.active_brush = btn.action_value
            
        # Brush Size command
        elif btn.action_type == "size":
            hud.brush_size = max(2, min(40, hud.brush_size + btn.action_value))
            hud.add_log(f"BRUSH SCALE ADJUSTED: {hud.brush_size}PX")
            
        # Control commands (UNDO, CLEAR, AI)
        elif btn.action_type == "control":
            if btn.action_value == "UNDO":
                canvas.undo()
                hud.add_log("CANVAS: RESTORED PREVIOUS STATE (UNDO)")
            elif btn.action_value == "CLEAR":
                canvas.clear()
                self.rm.play_sound("clear")
                # Spawn grid ripple and screen log
                hud.add_log("SYSTEM PURGE: CANVAS TRASHED")
            elif btn.action_value == "AI":
                hud.ai_enabled = not hud.ai_enabled
                btn.label = "AI: ACTIVE" if hud.ai_enabled else "AI: BYPASS"

    def draw(self, surface, active_brush, active_color, ai_enabled):
        """Draws the holographic panel, corner markings, and nested buttons."""
        if not self.visible:
            return
            
        # Draw transparent background panel
        panel_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        # Deep translucent navy background
        pygame.draw.rect(panel_surf, (8, 15, 30, 210), (0, 0, self.width, self.height))
        # Holographic border
        pygame.draw.rect(panel_surf, (0, 220, 255, 180), (0, 0, self.width, self.height), 1)
        
        # Add decorative sci-fi gridlines to the menu background
        for x_grid in range(20, self.width, 40):
            pygame.draw.line(panel_surf, (0, 220, 255, 30), (x_grid, 0), (x_grid, self.height), 1)
        for y_grid in range(20, self.height, 40):
            pygame.draw.line(panel_surf, (0, 220, 255, 30), (0, y_grid), (self.width, y_grid), 1)
            
        # Draw aesthetic corner bracket handles
        cr = 10
        # TL
        pygame.draw.line(panel_surf, (255, 255, 255), (0, 0), (cr, 0), 2)
        pygame.draw.line(panel_surf, (255, 255, 255), (0, 0), (0, cr), 2)
        # TR
        pygame.draw.line(panel_surf, (255, 255, 255), (self.width-1, 0), (self.width-1-cr, 0), 2)
        pygame.draw.line(panel_surf, (255, 255, 255), (self.width-1, 0), (self.width-1, cr), 2)
        # BL
        pygame.draw.line(panel_surf, (255, 255, 255), (0, self.height-1), (cr, self.height-1), 2)
        pygame.draw.line(panel_surf, (255, 255, 255), (0, self.height-1), (0, self.height-1-cr), 2)
        # BR
        pygame.draw.line(panel_surf, (255, 255, 255), (self.width-1, self.height-1), (self.width-1-cr, self.height-1), 2)
        pygame.draw.line(panel_surf, (255, 255, 255), (self.width-1, self.height-1), (self.width-1, self.height-1-cr), 2)
        
        # Render panel title header bar
        pygame.draw.rect(panel_surf, (0, 180, 255, 60), (1, 1, self.width-2, 28))
        pygame.draw.line(panel_surf, (0, 220, 255, 150), (0, 29), (self.width, 29), 1)
        
        # Blit the panel background
        surface.blit(panel_surf, (self.x, self.y))
        
        # Draw header text
        hdr_txt = self.title_font.render("NOVA HOLOGRAPHIC SELECTOR", True, (0, 240, 255))
        surface.blit(hdr_txt, (self.x + 15, self.y + 7))
        
        # Sync active/selected states for buttons before drawing
        for btn in self.buttons:
            if btn.action_type == "brush":
                btn.is_active = (btn.action_value == active_brush)
            elif btn.action_type == "color":
                btn.is_active = (btn.action_value == active_color)
            elif btn.action_type == "control" and btn.action_value == "AI":
                btn.is_active = ai_enabled
                btn.label = "AI: ACTIVE" if ai_enabled else "AI: BYPASS"
                btn.color = (0, 255, 100) if ai_enabled else (255, 30, 30)
                
            btn.draw(surface, self.font, self.x, self.y)

class HUD:
    """Manages the full-screen cyberpunk heads-up-display overlay and activity logs."""
    
    def __init__(self, win_width, win_height, resource_manager):
        self.width = win_width
        self.height = win_height
        self.rm = resource_manager
        
        # HUD state states
        self.active_brush = "NEON"
        self.active_color = (0, 240, 255)
        self.brush_size = 8
        self.ai_enabled = True
        
        # Activity log ticker
        self.logs = []
        self.add_log("NOVA CORE INITIALIZED...")
        self.add_log("SPATIAL CAMERA INTERACTION ENGAGED...")
        
        # Fonts
        self.hud_font = self.rm.get_font(12)
        self.hud_title = self.rm.get_font(16)
        self.log_font = self.rm.get_font(10)

    def add_log(self, message):
        """Pushes a message with a timestamp into the scrolling terminal log."""
        t_str = time.strftime("%H:%M:%S")
        self.logs.append(f"[{t_str}] {message}")
        # Keep logs capped to prevent overflow
        if len(self.logs) > 8:
            self.logs.pop(0)

    def draw(self, surface, fps, gesture_name, tracker_confidence):
        """Draws the HUD overlays, static frames, logs, and sensor reads."""
        # 1. Overlay a dark vignetted cyan tint around the edges
        vignette = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        # Draw thin cyan grid framing lines
        border_col = (0, 220, 255, 120)
        pygame.draw.rect(vignette, border_col, (10, 10, self.width-20, self.height-20), 1)
        pygame.draw.rect(vignette, (0, 100, 255, 15), (10, 10, self.width-20, self.height-20))
        
        # Tech brackets on screen borders
        tl = 25
        # Screen TL
        pygame.draw.line(vignette, (255, 255, 255), (10, 10), (10+tl, 10), 2)
        pygame.draw.line(vignette, (255, 255, 255), (10, 10), (10, 10+tl), 2)
        # Screen TR
        pygame.draw.line(vignette, (255, 255, 255), (self.width-10, 10), (self.width-10-tl, 10), 2)
        pygame.draw.line(vignette, (255, 255, 255), (self.width-10, 10), (self.width-10, 10+tl), 2)
        # Screen BL
        pygame.draw.line(vignette, (255, 255, 255), (10, self.height-10), (10+tl, self.height-10), 2)
        pygame.draw.line(vignette, (255, 255, 255), (10, self.height-10), (10, self.height-10-tl), 2)
        # Screen BR
        pygame.draw.line(vignette, (255, 255, 255), (self.width-10, self.height-10), (self.width-10-tl, self.height-10), 2)
        pygame.draw.line(vignette, (255, 255, 255), (self.width-10, self.height-10), (self.width-10, self.height-10-tl), 2)
        
        surface.blit(vignette, (0, 0))
        
        # 2. Render Top Status Bar
        top_bar = pygame.Surface((self.width - 40, 36), pygame.SRCALPHA)
        pygame.draw.rect(top_bar, (8, 15, 30, 160), (0, 0, self.width-40, 36))
        pygame.draw.rect(top_bar, (0, 200, 255, 80), (0, 0, self.width-40, 36), 1)
        pygame.draw.line(top_bar, (0, 240, 255, 200), (0, 35), (self.width-40, 35), 2)
        surface.blit(top_bar, (20, 15))
        
        # Top HUD Texts
        sys_title = self.hud_title.render("NOVA VISION CANVAS // ALPHA V1.0", True, (255, 255, 255))
        surface.blit(sys_title, (35, 23))
        
        # FPS and system health indicators
        fps_col = (0, 255, 100) if fps > 50 else (255, 120, 0)
        fps_txt = self.hud_font.render(f"SYS FPS: {fps:.1f}", True, fps_col)
        surface.blit(fps_txt, (self.width - 290, 25))
        
        conf_txt = self.hud_font.render(f"TRACK_CONF: {int(tracker_confidence * 100)}%", True, (0, 240, 255))
        surface.blit(conf_txt, (self.width - 165, 25))
        
        # 3. Render Bottom Navigation/Gestures guide
        bottom_bar = pygame.Surface((self.width - 40, 30), pygame.SRCALPHA)
        pygame.draw.rect(bottom_bar, (8, 15, 30, 160), (0, 0, self.width-40, 30))
        pygame.draw.rect(bottom_bar, (0, 200, 255, 80), (0, 0, self.width-40, 30), 1)
        surface.blit(bottom_bar, (20, self.height - 45))
        
        guide_txt = "☝ CURSOR (MOVE)   ✌ DRAW   🤏 ERASE (PINCH)   👍 SAVE (PHOTO)   ✋ CLEAR PALM (EXPLODE)   👌 MENU"
        g_surf = self.hud_font.render(guide_txt, True, (160, 220, 255))
        g_rect = g_surf.get_rect(center=(self.width//2, self.height - 30))
        surface.blit(g_surf, g_rect.topleft)

        # 4. Render Active Settings Panel (Left side)
        set_surf = pygame.Surface((180, 125), pygame.SRCALPHA)
        pygame.draw.rect(set_surf, (8, 15, 30, 140), (0, 0, 180, 125))
        pygame.draw.rect(set_surf, (0, 200, 255, 60), (0, 0, 180, 125), 1)
        surface.blit(set_surf, (20, 65))
        
        # Labels
        y_off = 72
        labels = [
            ("BRUSH TYPE", self.active_brush, (255, 255, 255)),
            ("BRUSH SIZE", f"{self.brush_size}PX", (255, 255, 255)),
            ("AI STABILIZE", "ENABLED" if self.ai_enabled else "BYPASS", (0, 255, 100) if self.ai_enabled else (255, 50, 50)),
            ("GESTURE", gesture_name, (255, 215, 0))
        ]
        for lbl, val, color in labels:
            lbl_surf = self.hud_font.render(f"{lbl}:", True, (130, 180, 210))
            val_surf = self.hud_font.render(val, True, color)
            surface.blit(lbl_surf, (30, y_off))
            surface.blit(val_surf, (120, y_off))
            y_off += 25
            
        # Draw small color rectangle selector preview in the settings box
        color_lbl = self.hud_font.render("BRUSH COLOR:", True, (130, 180, 210))
        surface.blit(color_lbl, (30, y_off))
        pygame.draw.rect(surface, self.active_color, (135, y_off + 2, 25, 10))
        pygame.draw.rect(surface, (255, 255, 255), (135, y_off + 2, 25, 10), 1)

        # 5. Render Scrolling Event Log terminal (Bottom Left)
        log_surf = pygame.Surface((280, 120), pygame.SRCALPHA)
        pygame.draw.rect(log_surf, (8, 15, 30, 140), (0, 0, 280, 120))
        pygame.draw.rect(log_surf, (0, 200, 255, 50), (0, 0, 280, 120), 1)
        
        # Header for logs
        pygame.draw.rect(log_surf, (0, 100, 150, 60), (0, 0, 280, 18))
        surface.blit(log_surf, (20, self.height - 180))
        
        log_hdr = self.hud_font.render("SYSTEM ACTIVITY DIALOG", True, (0, 220, 255))
        surface.blit(log_hdr, (28, self.height - 177))
        
        ly = self.height - 155
        for log in self.logs:
            txt = self.log_font.render(log, True, (0, 180, 220))
            surface.blit(txt, (30, ly))
            ly += 15
