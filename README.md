# Posture Police 🚨

A Python application that monitors your sitting posture using your webcam and MediaPipe pose detection.

## Features

- **Real-time Posture Monitoring**: Uses MediaPipe Pose to track your shoulders and ears
- **Calibration Mode**: Press 'C' to save your "good posture" baseline
- **Smart Detection**: Alerts when your ears drop more than 15% closer to your shoulders
- **Loud Alert**: Plays a sound and displays a fullscreen red overlay when bad posture is detected
- **Auto-Recovery**: Alert disappears immediately when you correct your posture

## Installation

### Option 1: Using a Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv_posture

# Activate it
source venv_posture/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Option 2: Install Directly

```bash
pip3 install -r requirements.txt
```

If you encounter permission errors, try:

```bash
pip3 install --user -r requirements.txt
```

Or install packages individually:

```bash
pip3 install opencv-python mediapipe numpy pygame
```

See `SETUP.md` for more detailed troubleshooting.

## Usage

1. Run the application:

```bash
python3 posture_police.py
```

**Note:** Make sure to use `python3` (not `python`) since this script requires Python 3.6 or higher.

2. Position yourself in front of your webcam and sit with good posture

3. Press **'C'** to calibrate your good posture position

4. The app will now monitor your posture. If you slouch for more than 3 seconds, you'll get an alert!

5. Press **'Q'** to quit

## Controls

- **'C'**: Calibrate good posture
- **'Q'**: Quit application

## How the Posture Detection Works

### The Math Behind It

The app uses vertical distance between your ears and shoulders as a posture metric:

1. **Landmark Detection**: MediaPipe Pose detects 33 body landmarks, including:

   - Left and right ears
   - Left and right shoulders

2. **Distance Calculation**:

   ```
   avg_ear_y = (left_ear_y + right_ear_y) / 2
   avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2
   distance = |avg_shoulder_y - avg_ear_y|
   ```

   Since ears are above shoulders on screen, this gives us the vertical separation.

3. **Calibration**:

   - When you press 'C', the app saves the current `distance` as `calibrated_distance`
   - This represents your "good posture" baseline

4. **Bad Posture Detection**:

   - If your ears drop 15% closer to shoulders, the current distance becomes:
     ```
     current_distance < 0.85 × calibrated_distance
     ```
   - If this condition persists for 3+ seconds → **ALERT!**

5. **Why This Works**:
   - When you slouch, your head tilts forward/down
   - This reduces the vertical distance between ears and shoulders
   - The 15% threshold accounts for natural movement while catching actual slouching
   - The 3-second delay prevents false alarms from temporary movements

## Troubleshooting

- **Pose not detected**: Ensure good lighting and that your upper body is visible
- **False alerts**: Re-calibrate ('C') when you're in your typical good posture position
- **Sound not working**: The app will create a placeholder `alert.wav` file automatically

## License

Free to use and modify!
