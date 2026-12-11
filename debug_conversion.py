#!/usr/bin/env python3
"""
Test audio conversion to mono WAV
"""
import os
import subprocess
import wave

def test_conversion():
    # Test with a simple ffmpeg command
    input_file = "test_input.mp3"  # You'll need to provide this
    output_file = "test_output.wav"
    
    if not os.path.exists(input_file):
        print(f"Please provide an actual audio file named {input_file}")
        return
    
    print("Testing mono conversion...")
    
    # Try the most basic mono conversion
    cmd = [
        'ffmpeg', '-i', input_file,
        '-ac', '1',           # Force mono
        '-ar', '16000',       # 16kHz sample rate
        '-acodec', 'pcm_s16le', # 16-bit PCM
        '-f', 'wav',          # WAV format
        '-y', output_file
    ]
    
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    
    if result.returncode == 0:
        print("Conversion successful!")
        
        # Check the resulting file
        try:
            wf = wave.open(output_file, "rb")
            print(f"Result: channels={wf.getnchannels()}, sampwidth={wf.getsampwidth()}, comptype={wf.getcomptype()}, framerate={wf.getframerate()}")
            wf.close()
        except Exception as e:
            print(f"Error checking output: {e}")
    else:
        print(f"Conversion failed: {result.stderr}")
    
    # Cleanup
    if os.path.exists(output_file):
        os.remove(output_file)

if __name__ == "__main__":
    test_conversion()
