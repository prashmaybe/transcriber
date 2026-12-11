#!/usr/bin/env python3
"""
Test the full transcription process
"""
import os
import wave
import json
import vosk

def test_full_transcription():
    # Test the latest converted WAV file
    wav_file = "c:/Users/prash/apps/transcriber/uploads/20260407_120819_Kadipur_30.wav"
    
    if not os.path.exists(wav_file):
        print(f"File not found: {wav_file}")
        return
    
    print(f"Testing full transcription: {wav_file}")
    
    # Load model
    model_path = "models/vosk-model-small-en-us-0.15"
    model = vosk.Model(model_path)
    
    # Process entire file
    wf = wave.open(wav_file, "rb")
    rec = vosk.KaldiRecognizer(model, wf.getframerate())
    
    results = []
    frames_per_chunk = 2000
    total_chunks = wf.getnframes() // frames_per_chunk
    
    print(f"Processing {total_chunks} chunks...")
    
    chunk_count = 0
    while True:
        data = wf.readframes(frames_per_chunk)
        if len(data) == 0:
            break
            
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            text = result.get('text', '')
            if text.strip():
                print(f"Chunk {chunk_count}: '{text}'")
                results.append(result)
        
        chunk_count += 1
        if chunk_count % 50 == 0:
            print(f"Progress: {chunk_count}/{total_chunks}")
    
    # Get final result
    final_result = json.loads(rec.FinalResult())
    final_text = final_result.get('text', '')
    
    if not final_text and results:
        final_text = ' '.join([r.get('text', '') for r in results if r.get('text', '').strip()])
    
    print(f"\n🎤 Final transcription: '{final_text}'")
    print(f"📊 Total results: {len(results)}")
    print(f"📊 Final result: '{final_text}'")
    
    wf.close()

if __name__ == "__main__":
    test_full_transcription()
