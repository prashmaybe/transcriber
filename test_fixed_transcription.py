#!/usr/bin/env python3
"""
Test the fixed transcription function
"""
import os
import sys
sys.path.append('.')

from app import transcribe_audio

def test_fixed_transcription():
    # Test the latest converted WAV file
    wav_file = "c:/Users/prash/apps/transcriber/uploads/20260407_120819_Kadipur_30.wav"
    
    if not os.path.exists(wav_file):
        print(f"File not found: {wav_file}")
        return
    
    print(f"Testing fixed transcription: {wav_file}")
    
    # Test the main transcription function
    result = transcribe_audio(wav_file, ['en', 'hi'])
    
    print(f"\n🎤 Result: {result['text']}")
    print(f"📊 Language: {result['language']}")
    print(f"📊 Segments: {len(result['segments'])}")
    
    if "No clear speech detected" in result['text']:
        print("❌ Still detecting no speech - issue persists")
    else:
        print("✅ Speech detected successfully!")

if __name__ == "__main__":
    test_fixed_transcription()
