#!/usr/bin/env python3
"""
Test script to verify Vosk models are working correctly
"""
import os
import vosk
import wave

def test_models():
    print("Testing Vosk models...")
    
    # Test English model
    try:
        model_path = 'models/vosk-model-small-en-us-0.15'
        if os.path.exists(model_path):
            print(f"Loading English model from {model_path}...")
            model = vosk.Model(model_path)
            print("English model loaded successfully!")
        else:
            print("English model not found")
    except Exception as e:
        print(f"English model error: {e}")
    
    # Test Hindi model
    try:
        model_path = 'models/vosk-model-small-hi-0.22'
        if os.path.exists(model_path):
            print(f"Loading Hindi model from {model_path}...")
            model = vosk.Model(model_path)
            print("Hindi model loaded successfully!")
        else:
            print("Hindi model not found")
    except Exception as e:
        print(f"Hindi model error: {e}")

if __name__ == "__main__":
    test_models()
