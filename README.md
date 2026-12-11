# Audio/Video Transcriber

A web-based application that transcribes audio and video files in English and Hindi using **free open-source Vosk speech recognition**.

## Features

- **Multi-format support**: Audio (MP3, WAV, M4A, FLAC, AAC) and Video (MP4, AVI, MOV, WMV, FLV, WebM)
- **Bilingual transcription**: English and Hindi language support
- **Drag & drop interface**: Easy file upload with modern UI
- **Real-time processing**: Shows progress during transcription
- **Export functionality**: Download transcripts as JSON
- **Copy to clipboard**: Quick copy of individual transcripts
- **100% Free & Open Source**: No API keys or paid services required
- **Offline Processing**: Models downloaded locally for privacy

## Prerequisites

1. **Python 3.8+** (Note: Python 3.14 may have compatibility issues)
2. **FFmpeg** (required for audio/video processing)

## Installation

1. **Install FFmpeg**:
   ```bash
   # Windows
   winget install ffmpeg
   
   # macOS
   brew install ffmpeg
   
   # Linux
   sudo apt-get install ffmpeg
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Start the application**:
   ```bash
   python app.py
   ```

2. **Open your browser** and go to `http://localhost:5000`

3. **Upload an audio or video file**:
   - Drag and drop the file onto the upload area
   - Or click "Browse Files" to select a file

4. **Wait for model download** (first time only):
   - English model (~40MB) downloads automatically
   - Hindi model (~40MB) downloads automatically
   - Models are cached locally for future use

5. **View and download** your transcripts

## API Endpoints

- `GET /`: Main web interface
- `POST /upload`: Upload and transcribe files
- `GET /download/<filename>`: Download transcript files
- `GET /health`: Health check endpoint

## Technical Details

- **Backend**: Flask web framework
- **Speech Recognition**: Vosk (Open-source, offline)
- **Video Processing**: MoviePy for audio extraction and conversion
- **Frontend**: HTML5, Tailwind CSS, JavaScript
- **Models**: Small English & Hindi models (40MB each)

## File Size Limits

- Maximum file size: 500MB
- Supported formats: MP4, AVI, MOV, WMV, FLV, WebM, MP3, WAV, M4A, FLAC, AAC

## Model Information

- **English Model**: `vosk-model-small-en-us-0.15` (~40MB)
- **Hindi Model**: `vosk-model-small-hi-0.22` (~40MB)
- **Models are downloaded automatically** on first use
- **Models are cached locally** in the `models/` directory
- **Processing is done offline** - no internet required after initial download

## Error Handling

The application includes comprehensive error handling for:
- Invalid file formats
- File size exceeded
- Audio extraction failures
- Model download errors
- Transcription errors
- Network issues (during model download)

## Performance Notes

- **First use**: Models download automatically (may take a few minutes)
- **Subsequent use**: Instant transcription with cached models
- Transcription time depends on file size and audio quality
- Video files are first converted to WAV before transcription
- Uses lightweight models optimized for speed and accuracy

## Troubleshooting

### Common Issues

1. **"Could not load model" error**:
   - Check internet connection for first-time model download
   - Ensure `models/` directory has write permissions
   - Models may take several minutes to download

2. **"FFmpeg not found" error**:
   - Install FFmpeg and ensure it's in your PATH
   - Restart your terminal/command prompt

3. **"Audio file must be WAV format" error**:
   - The app automatically converts files to WAV
   - This error indicates a conversion issue

4. **Python 3.14 compatibility issues**:
   - Some modules like `audioop` were removed in Python 3.14
   - Consider using Python 3.11-3.13 for best compatibility

5. **Slow transcription**:
   - First-time use includes model download
   - Subsequent transcriptions are much faster

## Advantages of Open Source Solution

- **No API costs**: Completely free to use
- **Privacy**: All processing done locally
- **No rate limits**: Transcribe as much as you want
- **Offline capability**: Works without internet after model download
- **Open source**: Fully transparent and customizable

## License

MIT License
