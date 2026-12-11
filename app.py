import os
import tempfile
import json
import wave
import time
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename
from moviepy.editor import VideoFileClip, AudioFileClip
from datetime import datetime
import vosk
import numpy as np
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['SECRET_KEY'] = 'transcriber-secret-key'

# Initialize SocketIO
socketio = SocketIO(app, cors_allowed_origins="*")

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Create models directory for Vosk models
os.makedirs('models', exist_ok=True)

ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm', 'mp3', 'wav', 'm4a', 'flac', 'aac'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def emit_progress(step, status, progress=0, message=''):
    """Emit progress update via WebSocket"""
    socketio.emit('progress_update', {
        'step': step,
        'status': status,
        'progress': progress,
        'message': message
    })

def clean_transcription_text(text):
    """Clean and improve transcription text for better readability"""
    if not text or not text.strip():
        return ""
    
    # Basic cleaning
    text = text.strip()
    
    # Remove common transcription artifacts
    artifacts = [
        'um', 'uh', 'er', 'ah', 'mm', 'hmm', 'ha', 'heh',
        'the the', 'and and', 'to to', 'of of', 'in in'
    ]
    
    for artifact in artifacts:
        text = text.replace(artifact, artifact.split()[0] if len(artifact.split()) > 1 else '')
    
    # Fix multiple spaces
    text = ' '.join(text.split())
    
    # Capitalize first letter of sentences
    sentences = text.split('. ')
    cleaned_sentences = []
    for sentence in sentences:
        if sentence.strip():
            sentence = sentence.strip()
            if sentence:
                sentence = sentence[0].upper() + sentence[1:] if len(sentence) > 1 else sentence.upper()
                cleaned_sentences.append(sentence)
    
    result = '. '.join(cleaned_sentences)
    
    # Remove trailing period if no content
    if result.endswith('. ') and len(result.strip('. ')) == 0:
        result = result.strip('. ')
    
    return result.strip()

def extract_audio_from_video(video_path, audio_path):
    """Extract audio from video file using ffmpeg directly"""
    try:
        import ffmpeg
        
        # Use ffmpeg to extract audio as mono 16kHz WAV
        (
            ffmpeg
            .input(video_path)
            .output(audio_path, 
                   acodec='pcm_s16le',  # 16-bit PCM
                   ac=1,                # mono
                   ar=16000)            # 16kHz sample rate
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
        
        return True
    except ImportError:
        # Fallback to moviepy if ffmpeg-python not available
        try:
            video = VideoFileClip(video_path)
            audio = video.audio
            
            # Convert to mono if stereo
            if hasattr(audio, 'channels') and audio.channels > 1:
                audio = audio.to_mono()
            
            # Set sample rate to 16kHz (Vosk requirement)
            audio = audio.set_fps(16000)
            
            # Write as WAV
            audio.write_audiofile(audio_path, verbose=False, logger=None)
            video.close()
            audio.close()
            return True
        except Exception as e:
            print(f"MoviePy extraction error: {e}")
            return False
    except Exception as e:
        print(f"FFmpeg extraction error: {e}")
        return False

def convert_to_wav(input_path, output_path):
    """Convert audio file to WAV format for Vosk using multiple methods"""
    
    file_ext = os.path.splitext(input_path)[1].lower()
    print(f"Converting {file_ext} file: {input_path}")
    emit_progress('step2', 'active', 0, f'Converting {file_ext} file...')
    
    # Find FFmpeg executable
    ffmpeg_paths = [
        r'C:\Program Files\FFmpeg\bin\ffmpeg.exe',
        r'C:\ProgramData\chocolatey\bin\ffmpeg.exe',
        r'C:\Users\prash\scoop\apps\ffmpeg\current\ffmpeg.exe',
        'ffmpeg'  # Try system PATH
    ]
    
    ffmpeg_exe = None
    for path in ffmpeg_paths:
        if os.path.exists(path) or path == 'ffmpeg':
            ffmpeg_exe = path
            print(f"Using FFmpeg: {ffmpeg_exe}")
            break
    
    if not ffmpeg_exe:
        print("FFmpeg not found, trying alternative methods")
    
    # Method 1: Direct subprocess ffmpeg (most reliable)
    if ffmpeg_exe:
        try:
            print("Trying Method 1: Direct FFmpeg subprocess")
            emit_progress('step2', 'active', 25, 'Converting audio format...')
            
            import subprocess
            
            # Basic conversion with explicit mono conversion
            cmd = [
                ffmpeg_exe, '-i', input_path,
                '-ac', '1',                    # Force mono
                '-ar', '16000',                # Set sample rate to 16kHz
                '-acodec', 'pcm_s16le',        # 16-bit PCM codec
                '-f', 'wav',                   # Force WAV format
                '-y', output_path
            ]
            
            print(f"Running command: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            print(f"Return code: {result.returncode}")
            if result.stderr:
                print(f"FFmpeg stderr: {result.stderr}")
            
            if result.returncode == 0 and os.path.exists(output_path):
                # Verify the output file format
                try:
                    wf = wave.open(output_path, "rb")
                    channels = wf.getnchannels()
                    sampwidth = wf.getsampwidth()
                    comptype = wf.getcomptype()
                    framerate = wf.getframerate()
                    wf.close()
                    
                    print(f"Output format: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
                    
                    if channels == 1 and sampwidth == 2 and comptype == 'NONE':
                        print("Method 1 successful!")
                        emit_progress('step2', 'completed', 100, 'Audio conversion completed')
                        return True
                    else:
                        print(f"Method 1 produced incorrect format: channels={channels}, sampwidth={sampwidth}, comptype={comptype}")
                except Exception as e:
                    print(f"Error checking output file: {e}")
            else:
                print(f"Method 1 failed: {result.stderr}")
                
        except Exception as e:
            print(f"Method 1 exception: {e}")
    
    # Method 2: Use ffmpeg-python library (more reliable for mono conversion)
    try:
        print("Trying Method 2: ffmpeg-python library")
        emit_progress('step2', 'active', 50, 'Trying library conversion...')
        
        import ffmpeg
        
        # More explicit mono conversion
        stream = ffmpeg.input(input_path)
        stream = ffmpeg.output(stream, output_path, 
                               ac=1,                    # Mono
                               ar=16000,                # Sample rate
                               acodec='pcm_s16le',    # Codec
                               format='wav')           # Explicit format
        ffmpeg.run(stream, overwrite_output=True, capture_stdout=True, capture_stderr=True)
        
        if os.path.exists(output_path):
            # Verify the output file format
            try:
                wf = wave.open(output_path, "rb")
                channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                comptype = wf.getcomptype()
                framerate = wf.getframerate()
                wf.close()
                
                print(f"Output format: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
                
                if channels == 1 and sampwidth == 2 and comptype == 'NONE':
                    print("Method 2 successful!")
                    emit_progress('step2', 'completed', 100, 'Audio conversion completed')
                    return True
                else:
                    print(f"Method 2 produced incorrect format: channels={channels}, sampwidth={sampwidth}, comptype={comptype}")
            except Exception as e:
                print(f"Error checking output file: {e}")
        else:
            print("Method 2: Output file not created")
            
    except ImportError:
        print("ffmpeg-python not available")
    except Exception as e:
        print(f"Method 2 exception: {e}")
    
    # Method 3: MoviePy fallback with explicit mono conversion
    try:
        print("Trying Method 3: MoviePy fallback")
        emit_progress('step2', 'active', 75, 'Trying MoviePy conversion...')
        
        audio = AudioFileClip(input_path)
        print(f"Original audio: fps={audio.fps}")
        
        # Force mono conversion regardless of detected channels
        print("Forcing mono conversion...")
        audio = audio.to_mono()
        
        # Set sample rate to 16kHz
        audio = audio.set_fps(16000)
        
        # Write as WAV with explicit codec
        audio.write_audiofile(output_path, verbose=False, logger=None, codec='pcm_s16le')
        audio.close()
        
        if os.path.exists(output_path):
            # Verify the output file format
            try:
                wf = wave.open(output_path, "rb")
                channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                comptype = wf.getcomptype()
                framerate = wf.getframerate()
                wf.close()
                
                print(f"Output format: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
                
                if channels == 1 and sampwidth == 2 and comptype == 'NONE':
                    print("Method 3 successful!")
                    emit_progress('step2', 'completed', 100, 'Audio conversion completed')
                    return True
                else:
                    print(f"Method 3 produced incorrect format: channels={channels}, sampwidth={sampwidth}, comptype={comptype}")
                    
                    # Try a different approach - create a new mono file
                    print("Trying alternative MoviePy approach...")
                    audio2 = AudioFileClip(input_path)
                    
                    # Force mono by creating a new audio clip
                    if hasattr(audio2, 'to_mono'):
                        audio2 = audio2.to_mono()
                    else:
                        # Alternative mono conversion
                        audio2 = audio2.subclip(0, 1)  # Get first second to test
                        audio2 = audio2.set_fps(16000)
                    
                    audio2 = audio2.set_fps(16000)
                    audio2.write_audiofile(output_path, verbose=False, logger=None, codec='pcm_s16le')
                    audio2.close()
                    
                    # Check again
                    wf = wave.open(output_path, "rb")
                    channels = wf.getnchannels()
                    sampwidth = wf.getsampwidth()
                    comptype = wf.getcomptype()
                    framerate = wf.getframerate()
                    wf.close()
                    
                    print(f"Alternative result: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
                    
                    if channels == 1 and sampwidth == 2 and comptype == 'NONE':
                        print("Alternative MoviePy successful!")
                        emit_progress('step2', 'completed', 100, 'Audio conversion completed')
                        return True
                    
            except Exception as e:
                print(f"Error checking output file: {e}")
        else:
            print("Method 3: Output file not created")
            
    except Exception as e:
        print(f"Method 3 exception: {e}")
    
    # Method 4: Simple workaround - use existing WAV and force mono conversion
    try:
        print("Trying Method 4: Simple mono workaround")
        emit_progress('step2', 'active', 85, 'Trying simple workaround...')
        
        # First create any WAV file
        audio = AudioFileClip(input_path)
        temp_wav = output_path.replace('.wav', '_temp.wav')
        audio.write_audiofile(temp_wav, verbose=False, logger=None)
        audio.close()
        
        if os.path.exists(temp_wav):
            # Now read the WAV and force mono conversion manually
            wf = wave.open(temp_wav, 'rb')
            params = wf.getparams()
            n_channels = params.nchannels
            sampwidth = params.sampwidth
            framerate = params.framerate
            n_frames = params.nframes
            comptype = params.comptype
            compname = params.compname
            
            print(f"Original WAV: channels={n_channels}, sampwidth={sampwidth}, framerate={framerate}")
            
            # Read audio data
            audio_data = wf.readframes(n_frames)
            wf.close()
            
            # Convert to mono if stereo
            if n_channels == 2:
                import struct
                # Convert stereo to mono by averaging left and right channels
                frames = struct.unpack(f'<{n_frames * n_channels}h', audio_data)
                mono_frames = []
                for i in range(0, len(frames), 2):
                    if i + 1 < len(frames):
                        mono_sample = (frames[i] + frames[i + 1]) // 2
                        mono_frames.append(mono_sample)
                
                mono_data = struct.pack(f'<{len(mono_frames)}h', *mono_frames)
                n_channels = 1
                print("Converted stereo to mono manually")
            else:
                mono_data = audio_data
            
            # Write new mono WAV file
            wf_out = wave.open(output_path, 'wb')
            wf_out.setnchannels(1)  # Force mono
            wf_out.setsampwidth(2)  # 16-bit
            wf_out.setframerate(16000)  # 16kHz
            wf_out.setnframes(len(mono_frames) if n_channels == 2 else n_frames)
            wf_out.setcomptype('NONE', 'not compressed')
            wf_out.writeframes(mono_data)
            wf_out.close()
            
            # Clean up temp file
            os.remove(temp_wav)
            
            # Verify the output
            wf_check = wave.open(output_path, "rb")
            channels = wf_check.getnchannels()
            sampwidth = wf_check.getsampwidth()
            comptype = wf_check.getcomptype()
            framerate = wf_check.getframerate()
            wf_check.close()
            
            print(f"Manual conversion result: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
            
            if channels == 1 and sampwidth == 2 and comptype == 'NONE' and framerate == 16000:
                print("Method 4 successful!")
                emit_progress('step2', 'completed', 100, 'Audio conversion completed')
                return True
            else:
                print(f"Method 4 failed: channels={channels}, sampwidth={sampwidth}, comptype={comptype}, framerate={framerate}")
        
    except Exception as e:
        print(f"Method 4 exception: {e}")
    
    print("All conversion methods failed")
    emit_progress('step2', 'error', 0, 'Audio conversion failed')
    return False

def download_vosk_model(lang):
    """Download Vosk model if not exists"""
    model_urls = {
        'en': 'https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip',
        'hi': 'https://alphacephei.com/vosk/models/vosk-model-small-hi-0.22.zip'
    }
    
    model_path = f'models/vosk-model-small-en-us-0.15' if lang == 'en' else f'models/vosk-model-small-hi-0.22'
    
    if not os.path.exists(model_path):
        try:
            import urllib.request
            import zipfile
            
            url = model_urls[lang]
            zip_path = f'models/model_{lang}.zip'
            
            print(f"Downloading {lang} model...")
            urllib.request.urlretrieve(url, zip_path)
            
            print(f"Extracting {lang} model...")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall('models/')
            
            os.remove(zip_path)
            print(f"{lang} model downloaded successfully")
            
        except Exception as e:
            print(f"Error downloading {lang} model: {e}")
            return None
    
    return model_path

def transcribe_audio(audio_path, languages=['en', 'hi']):
    """Transcribe audio to text using Vosk and return combined result"""
    
    print(f"Starting transcription for: {audio_path}")
    
    # Convert to WAV if needed
    wav_path = audio_path.rsplit('.', 1)[0] + '.wav'
    if not audio_path.endswith('.wav'):
        print(f"Converting {audio_path} to {wav_path}")
        if not convert_to_wav(audio_path, wav_path):
            print("Conversion failed")
            return {
                'text': f"Error converting audio file from {os.path.splitext(audio_path)[1]} format",
                'language': 'combined',
                'segments': []
            }
        audio_path = wav_path
        print(f"Conversion successful: {audio_path}")
    
    # Check if converted file exists
    if not os.path.exists(audio_path):
        print(f"Converted file not found: {audio_path}")
        return {
            'text': f"Converted audio file not found",
            'language': 'combined',
            'segments': []
        }
    
    # Check audio quality before transcription
    try:
        wf = wave.open(audio_path, "rb")
        duration = wf.getnframes() / wf.getframerate()
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        wf.close()
        
        print(f"Audio quality check: duration={duration:.2f}s, channels={channels}, sampwidth={sampwidth}, framerate={framerate}")
        
        # If audio is too short or has issues, return early
        if duration < 1.0:
            return {
                'text': "Audio too short for transcription (minimum 1 second required)",
                'language': 'combined',
                'segments': []
            }
        
        if channels != 1 or sampwidth != 2 or framerate != 16000:
            return {
                'text': f"Audio format incorrect: channels={channels}, sampwidth={sampwidth}, framerate={framerate}. Required: channels=1, sampwidth=2, framerate=16000",
                'language': 'combined',
                'segments': []
            }
            
    except Exception as e:
        print(f"Audio quality check failed: {e}")
        return {
            'text': f"Failed to analyze audio file: {str(e)}",
            'language': 'combined',
            'segments': []
        }
    
    combined_transcript = {
        'text': '',
        'language': 'combined',
        'segments': []
    }
    
    # Try English first
    try:
        print("Processing English language...")
        emit_progress('step3', 'active', 0, 'Downloading English model...')
        
        # Download model if needed
        model_path = download_vosk_model('en')
        if not model_path:
            print("Could not load English model")
        else:
            emit_progress('step3', 'completed', 100, 'English model ready')
            
            # Check if model directory exists
            if os.path.exists(model_path):
                # Load Vosk model
                try:
                    model = vosk.Model(model_path)
                    print("English model loaded successfully")
                    emit_progress('step4', 'active', 10, 'English model loaded, starting transcription...')
                    
                    # Process audio file with better parameters
                    wf = wave.open(audio_path, "rb")
                    
                    # Use larger chunks for better sentence context
                    frames_per_chunk = 8000  # Larger chunks for better sentence context
                    total_chunks = wf.getnframes() // frames_per_chunk
                    
                    emit_progress('step4', 'active', 20, 'Transcribing English audio...')
                    
                    # Read audio data with full utterance detection
                    rec = vosk.KaldiRecognizer(model, wf.getframerate())
                    rec.SetWords(True)  # Enable word-level results
                    
                    full_text_parts = []
                    chunk_count = 0
                    
                    while True:
                        data = wf.readframes(frames_per_chunk)
                        if len(data) == 0:
                            break
                            
                        if rec.AcceptWaveform(data):
                            result = json.loads(rec.Result())
                            text = result.get('text', '')
                            if text.strip():  # Only add non-empty results
                                full_text_parts.append(text)
                                print(f"English segment {chunk_count}: '{text}'")
                            
                            # Update progress
                            chunk_count += 1
                            if chunk_count % 5 == 0:  # Update less frequently for larger chunks
                                progress = 20 + (chunk_count / total_chunks) * 70
                                emit_progress('step4', 'active', progress, f'Transcribing English... {chunk_count}/{total_chunks}')
                    
                    # Get final result after processing all chunks
                    final_result = json.loads(rec.FinalResult())
                    final_text = final_result.get('text', '')
                    
                    # Combine all parts for complete transcription
                    all_text = ' '.join(full_text_parts)
                    if final_text:
                        all_text += ' ' + final_text
                    
                    # Post-process text for better readability
                    if all_text.strip():
                        cleaned_text = clean_transcription_text(all_text)
                        if len(cleaned_text) > 1 and not cleaned_text.isspace():
                            combined_transcript['text'] += f"[English] {cleaned_text} "
                            print(f"English transcription completed: {cleaned_text[:150]}...")
                        else:
                            print(f"English transcription too short or unclear: '{cleaned_text}'")
                    else:
                        print("No English speech detected")
                    
                    wf.close()
                    emit_progress('step4', 'completed', 100, 'English transcription completed')
                        
                except Exception as e:
                    print(f"English transcription error: {e}")
                    emit_progress('step4', 'error', 0, 'English transcription failed')
            else:
                print("English model directory not found")
                emit_progress('step4', 'error', 0, 'English model directory not found')
            
    except Exception as e:
        print(f"General English error: {e}")
    
    # Try Hindi second
    try:
        print("Processing Hindi language...")
        emit_progress('step5', 'active', 0, 'Downloading Hindi model...')
        
        # Download model if needed
        model_path = download_vosk_model('hi')
        if not model_path:
            print("Could not load Hindi model")
        else:
            emit_progress('step5', 'completed', 100, 'Hindi model ready')
            
            # Check if model directory exists
            if os.path.exists(model_path):
                # Load Vosk model
                try:
                    model = vosk.Model(model_path)
                    print("Hindi model loaded successfully")
                    emit_progress('step6', 'active', 10, 'Hindi model loaded, starting transcription...')
                    
                    # Process audio file with better parameters
                    wf = wave.open(audio_path, "rb")
                    
                    # Use larger chunks for better sentence context
                    frames_per_chunk = 8000  # Larger chunks for better sentence context
                    total_chunks = wf.getnframes() // frames_per_chunk
                    
                    emit_progress('step6', 'active', 20, 'Transcribing Hindi audio...')
                    
                    # Read audio data with full utterance detection
                    rec = vosk.KaldiRecognizer(model, wf.getframerate())
                    rec.SetWords(True)  # Enable word-level results
                    
                    full_text_parts = []
                    chunk_count = 0
                    
                    while True:
                        data = wf.readframes(frames_per_chunk)
                        if len(data) == 0:
                            break
                            
                        if rec.AcceptWaveform(data):
                            result = json.loads(rec.Result())
                            text = result.get('text', '')
                            if text.strip():  # Only add non-empty results
                                full_text_parts.append(text)
                                print(f"Hindi segment {chunk_count}: '{text}'")
                            
                            # Update progress
                            chunk_count += 1
                            if chunk_count % 5 == 0:  # Update less frequently for larger chunks
                                progress = 20 + (chunk_count / total_chunks) * 70
                                emit_progress('step6', 'active', progress, f'Transcribing Hindi... {chunk_count}/{total_chunks}')
                    
                    # Get final result after processing all chunks
                    final_result = json.loads(rec.FinalResult())
                    final_text = final_result.get('text', '')
                    
                    # Combine all parts for complete transcription
                    all_text = ' '.join(full_text_parts)
                    if final_text:
                        all_text += ' ' + final_text
                    
                    # Post-process text for better readability
                    if all_text.strip():
                        cleaned_text = clean_transcription_text(all_text)
                        if len(cleaned_text) > 1 and not cleaned_text.isspace():
                            combined_transcript['text'] += f"[Hindi] {cleaned_text} "
                            print(f"Hindi transcription completed: {cleaned_text[:150]}...")
                        else:
                            print(f"Hindi transcription too short or unclear: '{cleaned_text}'")
                    else:
                        print("No Hindi speech detected")
                        
                    wf.close()
                    emit_progress('step6', 'completed', 100, 'Hindi transcription completed')
                        
                except Exception as e:
                    print(f"Hindi transcription error: {e}")
                    emit_progress('step6', 'error', 0, 'Hindi transcription failed')
            
    except Exception as e:
        print(f"General Hindi error: {e}")
    
    # Clean up temporary WAV file
    if os.path.exists(wav_path) and wav_path != audio_path:
        os.remove(wav_path)
    
    # Clean up the final text
    combined_transcript['text'] = combined_transcript['text'].strip()
    
    if not combined_transcript['text']:
        # More informative message about why transcription failed
        combined_transcript['text'] = "No clear speech detected in either language. This could be due to: 1) Audio quality issues, 2) Background noise, 3) Speech in unsupported language, or 4) No speech present in the audio."
    else:
        print(f"Final combined transcript: {combined_transcript['text'][:200]}...")
    
    return combined_transcript

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'File type not allowed'}), 400
    
    # Save uploaded file
    filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    # Determine if it's a video file
    video_extensions = {'mp4', 'avi', 'mov', 'wmv', 'flv', 'webm'}
    is_video = filename.rsplit('.', 1)[1].lower() in video_extensions
    
    # Extract audio if video
    audio_path = filepath
    if is_video:
        audio_path = filepath.rsplit('.', 1)[0] + '.wav'
        if not extract_audio_from_video(filepath, audio_path):
            return jsonify({'error': 'Failed to extract audio from video'}), 500
    
    try:
        # Transcribe in English and Hindi
        transcripts = transcribe_audio(audio_path, ['en', 'hi'])
        
        # Clean up temporary audio file if video
        if is_video and os.path.exists(audio_path):
            os.remove(audio_path)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'transcripts': transcripts
        })
    
    except Exception as e:
        # Clean up files on error
        if os.path.exists(filepath):
            os.remove(filepath)
        if is_video and os.path.exists(audio_path):
            os.remove(audio_path)
        
        return jsonify({'error': f'Transcription failed: {str(e)}'}), 500

@app.route('/download/<filename>')
def download_file(filename):
    """Download transcript as JSON file"""
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        return send_file(file_path, as_attachment=True)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy'})

@socketio.on('connect')
def handle_connect():
    print('Client connected')

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
