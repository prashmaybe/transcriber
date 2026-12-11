#!/usr/bin/env python3
"""
Test audio conversion with ffmpeg
"""
import os
import tempfile
from app import convert_to_wav

def test_audio_conversion():
    print("Testing audio conversion...")
    
    # Create a simple test audio file path (you'll need to provide one)
    test_file = "test_audio.mp3"  # Replace with actual test file
    
    if os.path.exists(test_file):
        try:
            output_file = "test_output.wav"
            result = convert_to_wav(test_file, output_file)
            print(f"Conversion result: {result}")
            
            if result and os.path.exists(output_file):
                print("Audio conversion successful!")
                os.remove(output_file)
            else:
                print("Audio conversion failed!")
        except Exception as e:
            print(f"Test error: {e}")
    else:
        print(f"Test file {test_file} not found. Please provide a real audio file for testing.")

if __name__ == "__main__":
    test_audio_conversion()
