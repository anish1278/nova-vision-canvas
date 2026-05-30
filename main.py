import os
import time
import random
import pygame
import cv2
import numpy as np

# Import modules from src
from src.audio import ResourceManager
from src.camera import CameraStream
from src.tracker import HandTracker
from src.gesture import GestureRecognizer
from src.canvas import Canvas
from src.effects import SciFiGrid, CursorRing, ParticleSystem
from src.ui import HUD, HolographicMenu

def main():
    # Initialize Pygame
    pygame.init()
    pygame.display.set_caption("NOVA Vision Canvas")
    
    # Standard window size
    win_width = 1280
    win_height = 720
    screen = pygame.display.set_mode((win_width, win_height))
    clock = pygame.time.Clock()
    
    # Initialize Assets Directory & Resources
    project_dir = os.path.dirname(os.path.abspath(__file__))
    rm = ResourceManager(project_dir)
    rm.initialize_resources()
    
    # Create export folders if missing
    exports_dir = os.path.join(project_dir, "exports")
    os.makedirs(exports_dir, exist_ok=True)
    
    # Initialize Core Systems
    camera = CameraStream(src=0, width=win_width, height=win_height).start()
    tracker = HandTracker(max_hands=2, min_detection_confidence=0.7, min_tracking_confidence=0.7, smooth_alpha=0.22)
    gesture_rec = GestureRecognizer(history_len=4)
    canvas = Canvas(win_width, win_height)
    
    # Initialize VFX & UI Systems
    grid = SciFiGrid(win_width, win_height, cell_size=40)
    particles = ParticleSystem()
    cursor_ring = CursorRing()
    hud = HUD(win_width, win_height, rm)
    menu = HolographicMenu(win_width, win_height, rm)
    
    # Action Counters & Cooldowns
    save_hold_frames = 0
    save_hold_target = 65  # Frames to hold thumbs up to trigger save (~1.1s)
    save_cooldown = 0
    
    clear_hold_frames = 0
    clear_hold_target = 50  # Frames to hold open palm to clear (~0.8s)
    
    menu_toggle_cooldown = 0
    
    running = True
    print("[System] Entering main application loop...")
    hud.add_log("SYSTEM ONLINE. READY FOR SPATIAL INPUT.")
    
    while running:
        # 1. Process Pygame Events
        for event in pygame.event.shape if hasattr(pygame.event, 'shape') else pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_u:
                    # Key binding fallback for Undo
                    canvas.undo()
                    rm.play_sound("click")
                    hud.add_log("KEY CMD: UNDO ACTION")
                elif event.key == pygame.K_c:
                    # Key binding fallback for Clear
                    canvas.clear()
                    rm.play_sound("clear")
                    particles.spawn_explosion(win_width//2, win_height//2, (0, 240, 255), count=50)
                    grid.add_ripple(win_width//2, win_height//2, max_radius=400, speed=12, strength=45)
                    hud.add_log("KEY CMD: CLEAR CANVAS")
                    
        # Decrease cooldown counters
        if save_cooldown > 0:
            save_cooldown -= 1
        if menu_toggle_cooldown > 0:
            menu_toggle_cooldown -= 1
            
        # 2. Get Camera Frame
        grabbed, frame = camera.read()
        if not grabbed or frame is None:
            # If camera frame is not available yet, draw a placeholder screen and wait
            screen.fill((5, 8, 15))
            wait_text = rm.get_font(20).render("INITIALIZING SENSORS / CONNECTING OPTICAL FEED...", True, (0, 220, 255))
            wt_rect = wait_text.get_rect(center=(win_width//2, win_height//2))
            screen.blit(wait_text, wt_rect.topleft)
            pygame.display.flip()
            clock.tick(60)
            continue
            
        # Mirror camera frame horizontally so movement acts like a physical mirror
        frame = cv2.flip(frame, 1)
        
        # 3. Detect Hands and Smooth Landmarks
        hands_data = tracker.process_frame(frame, win_width, win_height)
        
        # 4. Render Background Webcam Image
        # Convert frame from OpenCV (BGR) to Pygame (RGB)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        bg_surface = pygame.image.frombuffer(frame_rgb.tobytes(), (frame_rgb.shape[1], frame_rgb.shape[0]), 'RGB')
        if bg_surface.get_size() != (win_width, win_height):
            bg_surface = pygame.transform.scale(bg_surface, (win_width, win_height))
            
        screen.blit(bg_surface, (0, 0))
        
        # Tint background webcam image dark-navy to make glowing neon drawing stand out
        tint = pygame.Surface((win_width, win_height), pygame.SRCALPHA)
        tint.fill((10, 16, 26, 175))
        screen.blit(tint, (0, 0))
        
        # 5. Process Hand Gestures & Spatial Interactions
        primary_gesture = "NONE"
        tracking_confidence = 0.0
        
        # Track active drawing state for this frame
        draw_active_this_frame = False
        erase_active_this_frame = False
        save_gesture_active = False
        clear_gesture_active = False
        
        cursor_pos = None  # To hold the cursor coordinates
        dwell_ratio = 0.0  # Hover-select progress
        
        # Clean gesture recognizer history for hands no longer present
        present_hands = [h["type"] for h in hands_data]
        for hand_type in ["Left", "Right"]:
            if hand_type not in present_hands:
                gesture_rec.clear_history(hand_type)
                
        # Handle hand landmarks and bind actions
        for hand in hands_data:
            landmarks = hand["smoothed"]
            hand_type = hand["type"]
            score = hand["score"]
            tracking_confidence = max(tracking_confidence, score)
            
            # Detect hand gesture
            gesture = gesture_rec.detect_gesture(landmarks, hand_type)
            primary_gesture = gesture  # Display primary gesture in HUD
            
            # Cursor point is always the Index Finger Tip (Landmark 8)
            index_tip = landmarks[8]
            
            # A. OK GESTURE -> TOGGLE FLOATING MENU
            if gesture == "MENU":
                if menu_toggle_cooldown == 0:
                    menu.visible = not menu.visible
                    if menu.visible:
                        menu.update_position(landmarks[9][0], landmarks[9][1])
                        hud.add_log("HOLO SELECTOR OPENED")
                    else:
                        hud.add_log("HOLO SELECTOR CLOSED")
                    rm.play_sound("menu_toggle")
                    # Spawn small ripple at hand location
                    grid.add_ripple(landmarks[9][0], landmarks[9][1], max_radius=150, strength=15)
                    menu_toggle_cooldown = 25  # Limit how fast menu toggles
            
            # B. DRAW MODE
            elif gesture == "DRAW":
                draw_active_this_frame = True
                cursor_pos = index_tip
                
                # If we just started drawing, initialize stroke
                if canvas.active_stroke is None:
                    canvas.start_stroke(hud.active_color, hud.active_brush, hud.brush_size)
                    grid.add_ripple(index_tip[0], index_tip[1], max_radius=180, strength=20)
                    hud.add_log(f"DRAWING: ENGAGED [{hud.active_brush}] BRUSH")
                    
                canvas.add_point_to_active(index_tip)
                
                # Spawn sparkles based on brush type
                particles.spawn_sparkle(index_tip[0], index_tip[1], hud.active_color)
                if hud.active_brush == "PARTICLE":
                    for _ in range(2):
                        particles.spawn_sparkle(index_tip[0], index_tip[1], hud.active_color)
                        
            # C. ERASE MODE
            elif gesture == "ERASE":
                erase_active_this_frame = True
                cursor_pos = index_tip
                
                # Erase strokes close to the cursor
                eraser_radius = hud.brush_size * 2 + 15
                original_len = len(canvas.strokes)
                canvas.strokes = [
                    s for s in canvas.strokes 
                    if not any(np.linalg.norm(np.array(p) - np.array(index_tip)) < eraser_radius for p in s.points)
                ]
                
                # If we erased a stroke, play clear sound and spawn sparks
                if len(canvas.strokes) < original_len:
                    rm.play_sound("hover")
                    hud.add_log("ERASED OBJECT SEGMENT")
                    
                # Spawn red electric sparks
                if random.random() < 0.4:
                    particles.spawn_sparkle(index_tip[0], index_tip[1], (255, 30, 30))
                    
            # D. SAVE ARTWORK (THUMBS UP)
            elif gesture == "SAVE":
                save_gesture_active = True
                cursor_pos = landmarks[4] # Thumbs tip
                
            # E. CLEAR CANVAS (OPEN PALM)
            elif gesture == "CLEAR":
                clear_gesture_active = True
                cursor_pos = landmarks[9] # Palm center
                
            # F. CURSOR MODE (SELECT / HOVER)
            elif gesture == "CURSOR":
                cursor_pos = index_tip
                
        # If we were drawing but the DRAW gesture was released, commit the stroke
        if not draw_active_this_frame and canvas.active_stroke is not None:
            canvas.end_stroke(hud.ai_enabled)
            hud.add_log("DRAWING: STROKE COMPLETED")
            
        # 6. Handle Long Hold Gestures (Save & Clear)
        # Handle Save (Thumbs Up Hold)
        if save_gesture_active and save_cooldown == 0:
            save_hold_frames += 1
            # Calculate dwell ratio for save visual meter
            dwell_ratio = min(1.0, save_hold_frames / save_hold_target)
            
            if save_hold_frames == 1:
                hud.add_log("PHOTO ARCHIVE QUEUED... HOLD STEADY")
                
            if save_hold_frames >= save_hold_target:
                # Play chime and execute save!
                rm.play_sound("save")
                
                # Save screenshot of screen
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                scr_name = f"screenshot_{timestamp}.png"
                scr_path = os.path.join(exports_dir, scr_name)
                
                # Save transparent drawing only
                drw_name = f"canvas_{timestamp}.png"
                drw_path = os.path.join(exports_dir, drw_name)
                
                # We need to temporarily render drawings on transparent canvas to save drawing-only PNG
                try:
                    # Save HUD screenshot
                    pygame.image.save(screen, scr_path)
                    
                    # Save transparent artwork
                    transparent_canvas = pygame.Surface((win_width, win_height), pygame.SRCALPHA)
                    transparent_canvas.fill((0, 0, 0, 0))
                    for stroke in canvas.strokes:
                        canvas._draw_stroke(transparent_canvas, stroke)
                    pygame.image.save(transparent_canvas, drw_path)
                    
                    hud.add_log(f"EXPORT SUCCESS: {scr_name}")
                    hud.add_log(f"VECTOR TRANSPARENT EXPORTED: {drw_name}")
                except Exception as e:
                    hud.add_log(f"EXPORT ERROR: {e}")
                    
                # Reset and trigger cooldown
                save_hold_frames = 0
                save_cooldown = 90  # 1.5s cooldown
        else:
            if not save_gesture_active:
                save_hold_frames = 0
                
        # Handle Clear (Open Palm Hold)
        if clear_gesture_active:
            clear_hold_frames += 1
            dwell_ratio = min(1.0, clear_hold_frames / clear_hold_target)
            
            if clear_hold_frames == 1:
                hud.add_log("SYS DISCHARGE ARMED... HOLD OPEN PALM")
                
            if clear_hold_frames >= clear_hold_target:
                canvas.clear()
                rm.play_sound("clear")
                # Spawn massive center-screen grid ripple and particles
                grid.add_ripple(win_width//2, win_height//2, max_radius=500, speed=14, strength=45)
                particles.spawn_explosion(win_width//2, win_height//2, (0, 220, 255), count=60)
                particles.spawn_explosion(win_width//2, win_height//2, (255, 0, 180), count=40)
                hud.add_log("CANVAS DISCHARGED: PURGE COMPLETE")
                clear_hold_frames = 0
        else:
            if not clear_gesture_active:
                clear_hold_frames = 0
                
        # 7. Update HUD Menu Hover Logic
        if menu.visible and cursor_pos is not None and not draw_active_this_frame and not erase_active_this_frame:
            # If the cursor pointer is active, let it hover/click buttons in the menu
            menu_dwell = menu.process_hover(cursor_pos[0], cursor_pos[1], canvas, hud)
            if menu_dwell > 0.0:
                dwell_ratio = menu_dwell
                
        # Move menu relative to hand center if menu gesture 👌 is active
        if primary_gesture == "MENU" and len(hands_data) > 0:
            hand_center = hands_data[0]["smoothed"][9]
            menu.update_position(hand_center[0], hand_center[1])
            
        # 8. Update Visual Systems
        grid.update()
        particles.update()
        cursor_ring.update()
        
        # Update settings link between HUD config and Canvas draw parameters
        hud.active_brush = hud.active_brush
        hud.active_color = hud.active_color
        hud.brush_size = hud.brush_size
        hud.ai_enabled = hud.ai_enabled
        
        # 9. Draw Screen Elements in Layers
        # Layer 1: Warping Background Sci-Fi Grid
        grid.draw(screen)
        
        # Layer 2: Neon Canvas Drawing
        canvas.draw(screen)
        
        # Layer 3: Particle Sparkles & Explosions
        # Create an additive blend canvas for particles to glow
        particle_surf = pygame.Surface((win_width, win_height))
        particle_surf.fill((0, 0, 0))
        particles.draw(particle_surf)
        screen.blit(particle_surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        
        # Layer 4: Holographic Control Panel Menu
        if menu.visible:
            menu.draw(screen, hud.active_brush, hud.active_color, hud.ai_enabled)
            
        # Layer 5: Real-Time HUD Overlay (Margins, Labels, Indicators, Logs)
        hud.draw(screen, clock.get_fps(), primary_gesture, tracking_confidence)
        
        # Layer 6: Dynamic Interactive Cursor Ring (Drawn on top)
        if cursor_pos is not None:
            c_mode = "CURSOR"
            if draw_active_this_frame:
                c_mode = "DRAW"
            elif erase_active_this_frame:
                c_mode = "ERASE"
            elif menu.visible:
                c_mode = "MENU"
                
            cursor_ring.draw(screen, cursor_pos[0], cursor_pos[1], c_mode, dwell_ratio)
            
        # Flip display buffers
        pygame.display.flip()
        clock.tick(60)  # Capped at 60 FPS for stability
        
    # Cleanup on exit
    camera.stop()
    tracker.close()
    pygame.quit()
    print("[System] Application terminated successfully.")

if __name__ == "__main__":
    main()
