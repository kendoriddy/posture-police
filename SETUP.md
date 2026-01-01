# Setup Instructions

## Option 1: Using a Virtual Environment (Recommended)

1. Create a virtual environment:

```bash
python3 -m venv venv
```

2. Activate the virtual environment:

```bash
source venv_posture/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python3 posture_police.py
```

## Option 2: Install Directly (if virtual environment doesn't work)

Try installing each package individually:

```bash
python3 -m pip install opencv-python
python3 -m pip install mediapipe
python3 -m pip install numpy
python3 -m pip install pygame
```

If you get permission errors, try with `--user` flag:

```bash
python3 -m pip install --user opencv-python mediapipe numpy pygame
```

## Troubleshooting

### MediaPipe Installation Issues

If you get an error like `module 'mediapipe' has no attribute 'solutions'`:

1. **Uninstall and reinstall MediaPipe:**

   ```bash
   pip3 uninstall mediapipe
   pip3 install --upgrade mediapipe
   ```

2. **Python 3.13 Compatibility:**
   MediaPipe may have compatibility issues with Python 3.13. If you continue to have problems:

   - Try using Python 3.11 or 3.12 instead
   - Or install from source: `pip3 install --no-binary mediapipe mediapipe`

3. **Check installation:**
   ```bash
   python3 -c "import mediapipe as mp; print(mp.__version__); print(hasattr(mp, 'solutions'))"
   ```
   Should output: `True`

### General Issues

- If you encounter permission errors, you may need to use `sudo` (not recommended) or install with `--user` flag
- For macOS, you might need to install some system dependencies first:
  ```bash
  brew install opencv
  ```

### OpenCV Camera Access

On macOS, you may need to grant camera permissions:

- System Settings > Privacy & Security > Camera
- Enable access for Terminal (or your IDE)
