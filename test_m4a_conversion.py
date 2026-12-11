#!/usr/bin/env python3
"""
Test M4A conversion with the actual file
"""
import os
import subprocess
import wave
from moviepy.editor import AudioFileClip

def test_conversion():
    input_file = "c:/Users/prash/apps/transcriber/uploads/20260407_115507_Kadipur_30.m4a"
    output_file = "c:/Users/prash/apps/transcriber/uploads/test_conversion.wav"
    
    if not os.path.exists(input_file):
        print(f"Input file not found: {input_file}")
        return
    
    print(f"Testing conversion of: {input_file}")
    
    # Test 1: ffmpeg-python
    try:
        print("\n=== Test 1: ffmpeg-python ===")
        import ffmpeg
        
        stream = ffmpeg.input(input_file)
        stream = ffmpeg.output(stream, output_file, 
                               ac=1,                    # Mono
                               ar=16000,                # Sample rate
                               acodec='pcm_s16le',    # Codec
                               format='wav')           # Explicit format
        
        print("Running ffmpeg-python...")
        ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)
        
        if os.path.exists(output_file):
            wf = wave.open(output_file, "rb")
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            comptype = wf.getcomptype()
            framerate = wf.getframerate()
            wf.close()
            
            print(f"ffmpeg-python result: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
            
            if channels == 1 and sampwidth == 2 and comptype == 'NONE':
                print("ffmpeg-python SUCCESS!")
                return
            else:
                print("ffmpeg-python failed to produce correct format")
        else:
            print("ffmpeg-python failed to create output file")
            
    except Exception as e:
        print(f"ffmpeg-python error: {e}")
    
    # Test 2: MoviePy
    try:
        print("\n=== Test 2: MoviePy ===")
        audio = AudioFileClip(input_file)
        
        print(f"Original audio: channels={getattr(audio, 'channels', 'unknown')}, fps={audio.fps}")
        
        # Convert to mono explicitly
        if hasattr(audio, 'channels') and audio.channels > 1:
            print("Converting to mono...")
            audio = audio.to_mono()
        
        # Set sample rate to 16kHz
        audio = audio.set_fps(16000)
        
        # Write as WAV with explicit codec
        audio.write_audiofile(output_file, verbose=False, logger=None, codec='pcm_s16le')
        audio.close()
        
        if os.path.exists(output_file):
            wf = wave.open(output_file, "rb")
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            comptype = wf.getcomptype()
            framerate = wf.getframerate()
            wf.close()
            
            print(f"MoviePy result: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
            
            if channels == 1 and sampwidth == 2 and comptype == 'NONE':
                print("MoviePy SUCCESS!")
                return
            else:
                print("MoviePy failed to produce correct format")
        else:
            print("MoviePy failed to create output file")
            
    except Exception as e:
        print(f"MoviePy error: {e}")
    
    # Cleanup
    if os.path.exists(output_file):
        os.remove(output_file)
    
    print("\n=== All tests failed ===")

if __name__ == "__main__":
    test_conversion()
