#!/usr/bin/env python3
"""
Test M4A conversion directly
"""
import os
import subprocess
import tempfile

def test_m4a_conversion():
    print("Testing M4A conversion with various methods...")
    
    # Test if ffmpeg is available
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, timeout=10)
        print(f"FFmpeg available: {result.returncode == 0}")
        if result.returncode != 0:
            print("FFmpeg error:", result.stderr)
    except Exception as e:
        print(f"FFmpeg not available: {e}")
        return
    
    # Test basic M4A conversion
    test_m4a = "test.m4a"  # You'll need to provide an actual M4A file
    if not os.path.exists(test_m4a):
        print(f"Please provide an actual M4A file named {test_m4a} for testing")
        return
    
    output_wav = "test_output.wav"
    
    # Method 1: Direct ffmpeg
    print("\n=== Method 1: Direct FFmpeg ===")
    try:
        cmd = [
            'ffmpeg', '-i', test_m4a,
            '-acodec', 'pcm_s16le',
            '-ac', '1',
            '-ar', '16000',
            '-y', output_wav
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        print(f"Return code: {result.returncode}")
        if result.returncode == 0:
            print("Success!")
        else:
            print("Error:", result.stderr)
    except Exception as e:
        print(f"Exception: {e}")
    
    # Method 2: With force format
    print("\n=== Method 2: FFmpeg with format specification ===")
    try:
        cmd = [
            'ffmpeg', '-i', test_m4a,
            '-f', 'wav',
            '-acodec', 'pcm_s16le',
            '-ac', '1',
            '-ar', '16000',
            '-y', output_wav
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        print(f"Return code: {result.returncode}")
        if result.returncode == 0:
            print("Success!")
        else:
            print("Error:", result.stderr)
    except Exception as e:
        print(f"Exception: {e}")
    
    # Cleanup
    if os.path.exists(output_wav):
        os.remove(output_wav)

if __name__ == "__main__":
    test_m4a_conversion()
