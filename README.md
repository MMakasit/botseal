# Botseal: Auto Refill Bot for Seal Online

**Botseal** is a standalone Python application designed to automate the potion refilling process in Seal Online (or similar MMORPGs). It uses image recognition and color monitoring to ensure your character never runs out of potions during AFK farming or grinding.

## 🚀 Features

*   **Standalone GUI**: Easy-to-use interface built with Tkinter.
*   **Image Recognition (Template Matching)**: Finds your potion stack anywhere in the inventory using OpenCV.
*   **Smart Search**: Automatically adjusts confidence levels (Smart Confidence) to find items even if the game renders them slightly differently.
*   **Auto-Color Learning**: Learns the "Full Potion" color state at startup to adapt to different lighting or screen filters.
*   **Auto Refill**: Automatically drags and drops potions from the inventory to the hotbar when the hotbar slot becomes empty (color change detected).
*   **Admin Mode Support**: Includes a batch file launcher to ensure proper permissions for mouse control.

## 🛠️ Installation & Requirements

1.  **Install Python**: Make sure you have Python installed (3.x).
2.  **Install Dependencies**:
    ```bash
    pip install opencv-python pillow pyautogui numpy
    ```
3.  **Run the Bot**:
    *   Double-click `run_botseal.bat` (Run as Administrator recommended).
    *   Or run via command line: `python botseal_refill.py`

## 📖 How to Use

1.  **Setup (One-Time)**:
    *   **Capture Potion**: Click "Capture Potion Image" and hover over your potion icon.
    *   **Set Area**: Define your inventory area (Top-Left to Bottom-Right).
    *   **Set Hotbar**: Place a potion in your hotbar, click "Set Hotbar", and hover over it.

2.  **Start Bot**:
    *   Check **"Enable Auto Refill"**.
    *   Press **"START Bot"**.
    *   **Switch to Game**: You have 3 seconds to switch to the game window so the bot can learn the initial "Full Potion" color.

## 🔧 Project Structure

*   `botseal_refill.py`: Main application code.
*   `run_botseal.bat`: Launcher script for Admin privileges.
*   `botseal_config.json`: Stores your coordinates and settings (auto-generated).
*   `potion_template.png`: The captured image of your potion (auto-generated).

## 📝 Note

This bot uses `pyautogui` for mouse control. Ensure you run it with Administrator privileges if the game blocks simulated inputs.

---
*Created by [Your Name/User]*
