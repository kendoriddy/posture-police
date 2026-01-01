#!/usr/bin/env python3
"""Diagnostic script to check if all dependencies are installed correctly"""

import sys

def check_import(module_name, package_name=None):
    """Check if a module can be imported"""
    if package_name is None:
        package_name = module_name
    
    try:
        module = __import__(module_name)
        version = getattr(module, '__version__', 'unknown')
        print(f"✓ {package_name}: installed (version: {version})")
        return True, module
    except ImportError as e:
        print(f"✗ {package_name}: NOT installed")
        print(f"  Install with: pip3 install {package_name}")
        return False, None

def check_mediapipe():
    """Special check for MediaPipe"""
    try:
        import mediapipe as mp
        version = getattr(mp, '__version__', 'unknown')
        
        # Check for solutions module
        if hasattr(mp, 'solutions'):
            print(f"✓ mediapipe: installed (version: {version})")
            print(f"  solutions module: ✓ available")
            return True
        else:
            print(f"✗ mediapipe: installed but corrupted")
            print(f"  The 'solutions' module is missing!")
            print(f"  Try: pip3 uninstall mediapipe && pip3 install --upgrade mediapipe")
            return False
    except ImportError:
        print(f"✗ mediapipe: NOT installed")
        print(f"  Install with: pip3 install mediapipe")
        return False

def main():
    print("Checking Posture Police dependencies...\n")
    
    all_ok = True
    
    # Check Python version
    print(f"Python version: {sys.version}")
    if sys.version_info < (3, 6):
        print("✗ Python 3.6+ required!")
        all_ok = False
    else:
        print("✓ Python version OK\n")
    
    # Check dependencies
    print("Checking dependencies:\n")
    
    ok, _ = check_import('cv2', 'opencv-python')
    all_ok = all_ok and ok
    
    mp_ok = check_mediapipe()
    all_ok = all_ok and mp_ok
    
    ok, _ = check_import('numpy')
    all_ok = all_ok and ok
    
    ok, _ = check_import('pygame')
    all_ok = all_ok and ok
    
    print("\n" + "="*50)
    if all_ok:
        print("✓ All dependencies are installed correctly!")
        print("You can run: python3 posture_police.py")
    else:
        print("✗ Some dependencies are missing or corrupted.")
        print("Please install missing packages and try again.")
    print("="*50)

if __name__ == "__main__":
    main()

