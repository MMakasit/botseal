import tkinter as tk
from tkinter import ttk, messagebox
import pyautogui
import threading
import time
import json
import os
from PIL import Image, ImageTk
import numpy as np
try:
    import cv2
except ImportError:
    cv2 = None

# --- Constants ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "botseal_config.json")
APP_TITLE = "Botseal: Auto Refill"
POTION_IMG = os.path.join(SCRIPT_DIR, "potion_template.png")
DEBUG_IMG = os.path.join(SCRIPT_DIR, "debug_view.png")

DEFAULT_CONFIG = {
    "inventory_area": None,  # (x1, y1, x2, y2)
    "hotbar_pos": None,      # (x, y)
    "hotbar_color": None,    # (r, g, b)
    "confidence": 0.7,
    "refill_cooldown": 2.0,
    "refill_enabled": False
}

class BotsealApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("350x500")
        self.root.resizable(False, False)
        # Keep window on top so user can see it over game (optional)
        self.root.attributes('-topmost', True)
        
        self.running = False
        self.config = self.load_config()
        self.temp_tl = None # For area selection
        
        self.create_widgets()
        self.update_status_loop()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    return {**DEFAULT_CONFIG, **json.load(f)}
            except:
                pass
        return DEFAULT_CONFIG.copy()

    def save_config(self):
        self.config["confidence"] = self.var_confidence.get()
        self.config["refill_enabled"] = self.var_refill_enabled.get()
        
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, indent=4)

    def create_widgets(self):
        style = ttk.Style()
        style.configure("TButton", font=("Segoe UI", 10))
        
        # --- Section 1: Setup ---
        frame_setup = ttk.LabelFrame(self.root, text=" 1. Setup ", padding=10)
        frame_setup.pack(fill="x", padx=10, pady=5)
        
        self.btn_capture = ttk.Button(frame_setup, text="Capture Potion Image (3s)", command=self.capture_potion)
        self.btn_capture.pack(fill="x", pady=2)
        
        self.btn_area = ttk.Button(frame_setup, text="Set Inventory Area (TopL -> BotR)", command=self.set_inventory_area)
        self.btn_area.pack(fill="x", pady=2)
        
        self.btn_hotbar = ttk.Button(frame_setup, text="Set Hotbar Dest & Check Color", command=self.set_hotbar)
        self.btn_hotbar.pack(fill="x", pady=2)

        # --- Section 2: Settings ---
        frame_conf = ttk.LabelFrame(self.root, text=" 2. Settings ", padding=10)
        frame_conf.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(frame_conf, text="Confidence:").pack(anchor="w")
        self.var_confidence = tk.DoubleVar(value=self.config["confidence"])
        self.scale_conf = ttk.Scale(frame_conf, from_=0.5, to=0.99, variable=self.var_confidence, 
                                    command=lambda v: self.lbl_conf.config(text=f"{float(v):.2f}"))
        self.scale_conf.pack(fill="x")
        self.lbl_conf = ttk.Label(frame_conf, text=f"{self.config['confidence']}")
        self.lbl_conf.pack(anchor="e")

        self.btn_test = ttk.Button(frame_conf, text="Test Search (Find Potion)", command=self.test_search)
        self.btn_test.pack(fill="x", pady=5)

        # --- Section 3: Control ---
        frame_ctrl = ttk.Frame(self.root, padding=10)
        frame_ctrl.pack(fill="both", expand=True)
        
        self.var_refill_enabled = tk.BooleanVar(value=self.config["refill_enabled"])
        cb = ttk.Checkbutton(frame_ctrl, text="Enable Auto Refill", variable=self.var_refill_enabled, command=self.save_config)
        cb.pack(pady=5)
        
        self.btn_start = ttk.Button(frame_ctrl, text="START Bot", command=self.toggle_bot)
        self.btn_start.pack(fill="x", pady=5)
        
        self.lbl_status = ttk.Label(frame_ctrl, text="Status: STOPPED", foreground="red")
        self.lbl_status.pack(pady=5)
        
        self.lbl_debug = ttk.Label(frame_ctrl, text="Debug: ---")
        self.lbl_debug.pack()

    # --- Actions ---
    def capture_potion(self):
        self.countdown(self.btn_capture, "Hover Potion", 3)
        x, y = pyautogui.position()
        # Capture 40x40 around mouse 
        # Region format is (left, top, width, height)
        region = (x - 20, y - 20, 40, 40)
        try:
            # Force delete old file if likely permission/cache issue
            if os.path.exists(POTION_IMG):
                try:
                    os.remove(POTION_IMG)
                except PermissionError:
                    messagebox.showerror("Error", "Access Denied: Cannot delete old image.\nClose other programs/viewers.")
                    return

            img = pyautogui.screenshot(region=region)
            img.save(POTION_IMG)
            
            # Verify file time & Real Size
            t = time.strftime('%H:%M:%S')
            real_w, real_h = img.size
            messagebox.showinfo("Success", f"Saved New Potion Image!\nTime: {t}\nActual Size: {real_w}x{real_h} pixels\n(Old file was deleted)")
            self.btn_capture.config(text="Capture Potion Image (3s)")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def set_inventory_area(self):
        self.countdown(self.btn_area, "Hover Top-Left", 3)
        gx, gy = pyautogui.position()
        self.temp_tl = (gx, gy)
        
        self.countdown(self.btn_area, "Hover Bot-Right", 3)
        bx, by = pyautogui.position()
        
        x1, y1 = min(self.temp_tl[0], bx), min(self.temp_tl[1], by)
        x2, y2 = max(self.temp_tl[0], bx), max(self.temp_tl[1], by)
        
        self.config["inventory_area"] = (x1, y1, x2, y2)
        self.save_config()
        self.btn_area.config(text=f"Area: {x1},{y1} - {x2},{y2}")
        messagebox.showinfo("Success", "Inventory Area Saved")

    def set_hotbar(self):
        self.countdown(self.btn_hotbar, "Hover Hotbar", 3)
        x, y = pyautogui.position()
        color = pyautogui.pixel(x, y)
        
        self.config["hotbar_pos"] = (x, y)
        self.config["hotbar_color"] = color
        self.save_config()
        messagebox.showinfo("Success", f"Hotbar Set: {x},{y} | Color: {color}")
        self.btn_hotbar.config(text="Set Hotbar Dest & Check Color")

    def find_potion(self, debug=False):
        if not self.config["inventory_area"]:
            return None
        
        region = self.config["inventory_area"]
        conf = self.config["confidence"]
        
        try:
            if debug:
                # Capture what the bot sees for debugging ONLY in debug mode
                debug_shot = pyautogui.screenshot(region=region)
                debug_shot.save(DEBUG_IMG)
            
            # gray=True helps with slight color variations
            pos = pyautogui.locateCenterOnScreen(POTION_IMG, region=region, confidence=conf, grayscale=True)
            return pos
        except pyautogui.ImageNotFoundException:
            # Image is already saved to DEBUG_IMG 
            return None
        except Exception as e:
            print(f"Error finding potion: {e}")
            return None

    def test_search(self):
        if not os.path.exists(POTION_IMG):
            messagebox.showerror("Error", "No potion image found! Capture one first.")
            return

        if not self.config["inventory_area"]:
            messagebox.showerror("Error", "Inventory area not set!")
            return

        # Give user time to switch to game
        self.countdown(self.btn_test, "Switch to Game", 5)
        self.btn_test.config(text="Test Search (Find Potion)") 

        self.lbl_debug.config(text="Searching...", foreground="orange")
        self.root.update()
        
        # Smart Search: Try current confidence first, then lower it if broken
        start_conf = self.config["confidence"]
        found_pos = None
        working_conf = 0.0
        
        # Try from Start Confidence down to 0.4
        test_confs = [start_conf, 0.8, 0.7, 0.6, 0.5, 0.4]
        # Remove duplicates and sort descending
        test_confs = sorted(list(set(test_confs)), reverse=True)
        
        region = self.config["inventory_area"]
        
        for conf in test_confs:
            if conf > start_conf: continue # Skip higher than set (optional)
            
            try:
                print(f"Testing confidence: {conf}")
                # Pass debug=True to save image during test
                pos = pyautogui.locateCenterOnScreen(POTION_IMG, region=region, confidence=conf, grayscale=True)
                if pos:
                    found_pos = pos
                    working_conf = conf
                    break
            except:
                pass
        
        # Save debug image regardless
        try:
            if not found_pos:
                pyautogui.screenshot(region=region).save(DEBUG_IMG)
        except: pass

        if found_pos:
            self.lbl_debug.config(text=f"Found @ Conf {working_conf:.2f}", foreground="green")
            
            # If found at lower confidence, warn user
            if working_conf < start_conf:
                msg = f"Found at: {found_pos}\nBUT only with Confidence: {working_conf:.2f}\n\nYour setting ({start_conf}) is too high.\nI recommend lowering it to {working_conf:.2f}"
            else:
                msg = f"Success! Found at: {found_pos}\nConfidence: {working_conf:.2f}"
                
            # Move mouse to show user
            try:
                pyautogui.moveTo(found_pos)
                time.sleep(0.2)
                pyautogui.click(found_pos)
            except: pass

            messagebox.showinfo("Result", msg)
        else:
            self.lbl_debug.config(text="Not Found", foreground="red")
            messagebox.showwarning("Failed", f"Potion NOT found even at 0.4 confidence.\n\nDebug Image Saved at:\n{DEBUG_IMG}\n\nPlease check if the Game Window is blocked or Potion is hidden.")


    def countdown(self, btn, prefix, sec):
        for i in range(sec, 0, -1):
            btn.config(text=f"{prefix} ({i}s)...")
            self.root.update()
            time.sleep(1)

    def toggle_bot(self):
        if not self.running:
            # START Sequence
            if self.config["refill_enabled"]:
                if not self.config["hotbar_pos"]:
                    messagebox.showerror("Error", "Hotbar Position not set!")
                    return
                
                # Learning Sequence (User request)
                self.countdown(self.btn_start, "Switch to Game (Learn Color)", 3)
                
                # Capture current color as "Full Potion" color
                hx, hy = self.config["hotbar_pos"]
                try:
                    current_color = pyautogui.pixel(hx, hy)
                    self.config["hotbar_color"] = current_color
                    self.lbl_debug.config(text=f"Learned Color: {current_color}", foreground="blue")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to learn color: {e}")
                    return

            self.running = True
            self.btn_start.config(text="STOP Bot")
            self.lbl_status.config(text="Status: RUNNING", foreground="green")
            threading.Thread(target=self.bot_loop, daemon=True).start()
        else:
            # STOP Sequence
            self.running = False
            self.btn_start.config(text="START Bot")
            self.lbl_status.config(text="Status: STOPPED", foreground="red")

    def bot_loop(self):
        while self.running:
            if self.config["refill_enabled"]:
                self.check_and_refill()
            time.sleep(1.0) # Check every 1 second (adjust if needed)

    def check_and_refill(self):
        # 1. Check Hotbar Color
        if not self.config["hotbar_pos"] or not self.config["hotbar_color"]:
            return
        
        hx, hy = self.config["hotbar_pos"]
        target_color = self.config["hotbar_color"]
        
        try:
            current_color = pyautogui.pixel(hx, hy)
            
            # Simple color distance check
            diff = sum([abs(c - t) for c, t in zip(current_color, target_color)])
            
            # If color is DIFFERENT (diff > 20), it means potion is GONE/Used -> Refill
            if diff > 20: 
                self.lbl_debug.config(text=f"Refill Needed! (Diff: {diff})", foreground="orange")
                self.perform_refill(hx, hy)
            else:
                self.lbl_debug.config(text=f"Monitoring... (Diff: {diff})", foreground="green")  
                
        except Exception as e:
            print(f"Error checking pixel: {e}")
            self.lbl_debug.config(text="Pixel Error", foreground="red")

    def perform_refill(self, dest_x, dest_y):
        # 2. Find Potion
        pos = self.find_potion(debug=False)
        
        if pos:
            self.drag_item(pos[0], pos[1], dest_x, dest_y)
            self.lbl_debug.config(text=f"Refilled!", foreground="blue")
            time.sleep(self.config["refill_cooldown"]) # Wait before checking again
        else:
            self.lbl_debug.config(text="Potion Not Found!", foreground="red")

    def drag_item(self, start_x, start_y, end_x, end_y):
        # Human-like drag
        pyautogui.moveTo(start_x, start_y, duration=0.1)
        pyautogui.mouseDown()
        time.sleep(0.1)
        pyautogui.moveTo(end_x, end_y, duration=0.2)
        time.sleep(0.1)
        pyautogui.mouseUp()
        time.sleep(0.1)


    def update_status_loop(self):
        # Update debug info if needed
        self.root.after(100, self.update_status_loop)

if __name__ == "__main__":
    root = tk.Tk()
    app = BotsealApp(root)
    root.mainloop()
