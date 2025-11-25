# AI Voice Interview Backend

FastAPI backend service providing speech-to-text transcription using OpenAI Whisper.

## Features

- **POST /stt** - Speech-to-text endpoint accepting audio files
- **OpenAI Whisper Integration** - Uses "small" model for accurate transcription
- **Multiple Audio Formats** - Supports WebM, WAV, MP3, MP4
- **Error Handling** - Comprehensive validation and error responses
- **Logging & Metrics** - Request tracking and performance monitoring
- **CORS Enabled** - Ready for frontend integration

## Quick Start

### Local Development

1. **Create Virtual Environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # macOS/Linux
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run Server**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

4. **Test API**
   ```bash
   # Health check
   curl http://localhost:8000/health
   
   # API documentation
   curl http://localhost:8000/docs
   ```

### Docker Deployment

1. **Build Image**
   ```bash
   docker build -t ai-interview-backend .
   ```

2. **Run Container**
   ```bash
   docker run -p 8000:8000 ai-interview-backend
   ```

### Using Docker Compose

```bash
# From project root
docker-compose up backend
```

## API Documentation

### POST /stt

Transcribe audio to text using Whisper.

**Request:**
- Method: POST
- Content-Type: multipart/form-data
- Body: file (audio blob)

**Supported Formats:**
- audio/webm
- audio/wav  
- audio/mpeg
- audio/mp3
- audio/mp4

**Response (200 OK):**
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "transcript": "Hello, this is a sample test for Whisper transcription.",
  "language": "en",
  "duration_seconds": 4.6,
  "time_ms": 4234
}
```

**Error Responses:**
- `400` - Bad Request (missing file, invalid format)
- `413` - Payload Too Large (> 15MB)
- `500` - Internal Server Error (transcription failed)

## Sample Usage

### cURL Examples

```bash
# Test with audio file
curl -X POST \
  -F "file=@sample.mp3" \
  http://localhost:8000/stt

# Expected response
{
  "request_id": "abc-123-def",
  "transcript": "Hello, this is a sample test for Whisper transcription.",
  "language": "en", 
  "duration_seconds": 5.2,
  "time_ms": 3456
}
```

### Python Client Example

```python
import requests

url = "http://localhost:8000/stt"
files = {"file": open("recording.wav", "rb")}
response = requests.post(url, files=files)
print(response.json())
```

## Performance Notes

### Model Selection
- **small** - Default, good balance of speed/accuracy (~244MB)
- **base** - Faster, less accurate (~74MB)
- **medium** - More accurate, slower (~769MB, GPU recommended)
- **large** - Best accuracy, requires GPU (~1550MB)

### GPU Acceleration
Uncomment GPU dependencies in requirements.txt for CUDA support:
```bash
# torch==2.1.1+cu118 --index-url https://download.pytorch.org/whl/cu118
# torchaudio==2.1.1+cu118 --index-url https://download.pytorch.org/whl/cu118
```

### Production Considerations
- **Rate Limiting**: Implement request rate limits
- **File Size Limits**: Current limit 15MB (configurable)
- **Authentication**: Add Firebase auth token verification
- **Monitoring**: Use structured logging for observability
- **Scaling**: Consider async processing for large files

## Security & Authentication

### Firebase Integration (TODO)
```python
# Add to endpoint
from firebase_admin import auth

async def verify_token(authorization: str = Header(None)):
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(401, "Missing auth token")
    
    token = authorization.split(' ')[1]
    try:
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception:
        raise HTTPException(401, "Invalid auth token")

# Use in endpoint
@app.post("/stt")
async def speech_to_text(
    file: UploadFile = File(...),
    user_token: dict = Depends(verify_token)
):
    # ... existing logic
```

## Development

### Testing
```bash
# Run with test audio
python -m pytest tests/ -v

# Manual testing
curl -X POST -F "file=@test_audio.wav" http://localhost:8000/stt
```

### Environment Variables
```bash
# Optional configurations
export WHISPER_MODEL=small          # Model size
export MAX_FILE_SIZE_MB=15          # Upload limit
export TEMP_DIR=/tmp/audio          # Temp files
export LOG_LEVEL=INFO               # Logging level
```

## Troubleshooting

### Common Issues

1. **Model Download Failed**
   ```bash
   # Pre-download model
   python -c "import whisper; whisper.load_model('small')"
   ```

2. **CUDA Memory Error** 
   ```bash
   # Use CPU-only version or smaller model
   pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
   ```

3. **FFmpeg Not Found**
   ```bash
   # Install FFmpeg
   # Windows: Download from https://ffmpeg.org/
   # Ubuntu: apt install ffmpeg
   # macOS: brew install ffmpeg
   ```

4. **Permission Denied (Docker)**
   ```bash
   # Fix temp directory permissions
   chmod 777 /tmp/audio
   ```

### Logs
Check application logs for detailed error information:
```bash
# View logs
docker-compose logs backend -f
```

## API Endpoints

- `GET /` - Root endpoint with status
- `GET /health` - Health check with model status  
- `GET /docs` - Interactive API documentation (Swagger UI)
- `POST /stt` - Speech-to-text transcription

## License

MIT License - See LICENSE file for details.