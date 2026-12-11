#!/usr/bin/env python3
"""
Test the actual audio file and conversion process
"""
import os
import wave
import json
import vosk

def test_audio_file():
    # Test the latest converted WAV file
    wav_file = "c:/Users/prash/apps/transcriber/uploads/20260407_120819_Kadipur_30.wav"
    
    if not os.path.exists(wav_file):
        print(f"File not found: {wav_file}")
        return
    
    print(f"Testing audio file: {wav_file}")
    
    # Check audio format
    try:
        wf = wave.open(wav_file, "rb")
        duration = wf.getnframes() / wf.getframerate()
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        comptype = wf.getcomptype()
        framerate = wf.getframerate()
        wf.close()
        
        print(f"Audio format: duration={duration:.2f}s, channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
        
        if channels != 1 or sampwidth != 2 or framerate != 16000:
            print("❌ Audio format is NOT correct for Vosk!")
            return False
        else:
            print("✅ Audio format is correct for Vosk!")
    
    except Exception as e:
        print(f"Error reading audio file: {e}")
        return False
    
    # Test Vosk model loading
    try:
        model_path = "models/vosk-model-small-en-us-0.15"
        if not os.path.exists(model_path):
            print(f"❌ Model not found: {model_path}")
            return False
        
        print(f"Loading model: {model_path}")
        model = vosk.Model(model_path)
        print("✅ Model loaded successfully!")
        
        # Test transcription on first few seconds
        wf = wave.open(wav_file, "rb")
        rec = vosk.KaldiRecognizer(model, wf.getframerate())
        
        # Read first 10 seconds
        frames_to_read = int(10 * wf.getframerate())
        data = wf.readframes(frames_to_read)
        
        print(f"Testing transcription on first 10 seconds ({frames_to_read} frames)...")
        
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            text = result.get('text', '')
            print(f"🎤 Transcription result: '{text}'")
            
            if text.strip():
                print("✅ Transcription successful!")
            else:
                print("⚠️ Transcription empty but successful!")
        else:
            print("❌ Transcription failed!")
        
        wf.close()
        
    except Exception as e:
        print(f"❌ Vosk error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    test_audio_file()
