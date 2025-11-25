# AI Voice-Based Mock Interview Platform

A production-ready prototype featuring FastAPI backend with OpenAI Whisper integration and React frontend for speech-to-text transcription.

![AI Voice Interview Demo](https://img.shields.io/badge/Demo-Live-brightgreen) 
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-blue)
![React](https://img.shields.io/badge/React-18.2-blue)
![Whisper](https://img.shields.io/badge/OpenAI_Whisper-Latest-orange)

## 🎯 Overview

This demo application showcases real-time speech-to-text transcription capabilities for interview scenarios. Built with modern web technologies, it provides a seamless audio recording and transcription experience.

### Key Features

- 🎤 **Real-time Audio Recording** - Browser-based recording with MediaRecorder API
- 🤖 **AI-Powered Transcription** - OpenAI Whisper "small" model for accurate speech-to-text
- 🌐 **RESTful API** - FastAPI backend with comprehensive error handling
- 📱 **Responsive UI** - React frontend with professional design
- 🐳 **Docker Ready** - Containerized deployment with docker-compose
- 🔒 **Auth Placeholder** - Firebase authentication integration points
- ⚡ **Performance Optimized** - Efficient processing and file handling

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose (optional)
- FFmpeg (for audio processing)

### 1. Clone Repository

```bash
git clone <repository-url>
cd ai-voice-interview
```

### 2. Start Backend (FastAPI)

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: `http://localhost:8000`

### 3. Start Frontend (React)

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend will be available at: `http://localhost:3000`

### 4. Test the Application

1. **Open** `http://localhost:3000` in your browser
2. **Allow** microphone permissions when prompted
3. **Click** "Start Recording" and speak clearly for 5-10 seconds
4. **Try saying**: *"Hello, this is a sample test for Whisper transcription."*
5. **Click** "Stop Recording" then "Transcribe Audio"
6. **View** the transcription results

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Build and run both services
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Individual Docker Containers

```bash
# Backend only
cd backend
docker build -t ai-interview-backend .
docker run -p 8000:8000 ai-interview-backend

# Frontend only (for production)
cd frontend
docker build -f Dockerfile.prod -t ai-interview-frontend .
docker run -p 3000:3000 ai-interview-frontend
```

## 📡 API Documentation

### POST /stt - Speech to Text

Transcribes uploaded audio files using OpenAI Whisper.

**Request:**
```bash
curl -X POST \
  -F "file=@recording.wav" \
  http://localhost:8000/stt
```

**Response (200 OK):**
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "transcript": "Hello, this is a sample test for Whisper transcription.",
  "language": "en",
  "duration_seconds": 5.2,
  "time_ms": 3456
}
```

**Supported Audio Formats:**
- audio/webm
- audio/wav
- audio/mpeg (mp3)
- audio/mp4

**Error Responses:**
- `400` - Bad Request (missing/invalid file)
- `413` - Payload Too Large (>15MB)
- `500` - Internal Server Error (transcription failed)

### Additional Endpoints

- `GET /` - Health check
- `GET /health` - Detailed health status
- `GET /docs` - Interactive API documentation (Swagger UI)

## 🧪 Testing

### Manual Testing

**Test Phrases (Recommended):**
```
"Hello, this is a sample test for Whisper transcription."
"The quick brown fox jumps over the lazy dog."
"I am testing the AI voice interview platform today."
"This demo shows speech-to-text functionality using OpenAI Whisper."
```

**Expected Accuracy:** 95%+ for clear English speech

### cURL Testing

```bash
# Test with audio file
curl -X POST \
  -F "file=@sample.mp3" \
  http://localhost:8000/stt

# Test health endpoint
curl http://localhost:8000/health

# View API documentation
open http://localhost:8000/docs
```

### Python Testing

```python
import requests

# Test transcription
url = "http://localhost:8000/stt"
files = {"file": open("test_audio.wav", "rb")}
response = requests.post(url, files=files)
print(response.json())
```

## 🏗️ Project Structure

```
ai-voice-interview/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── requirements.txt     # Python dependencies
│   ├── Dockerfile          # Backend container
│   └── README.md           # Backend documentation
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── AudioRecorder.jsx  # Main recording component
│   │   ├── App.jsx         # Root application
│   │   ├── index.js        # React entry point
│   │   └── styles.css      # Application styles
│   ├── public/
│   │   └── index.html      # HTML template
│   ├── package.json        # Node.js dependencies
│   └── README.md          # Frontend documentation
├── docker-compose.yml      # Multi-service deployment
└── README.md              # This file
```

## ⚙️ Configuration

### Backend Configuration

**Environment Variables:**
```bash
# Optional configurations
WHISPER_MODEL=small          # Model size (base|small|medium|large)
MAX_FILE_SIZE_MB=15          # Upload limit
TEMP_DIR=/tmp/audio          # Temporary files directory
LOG_LEVEL=INFO               # Logging level
```

**Model Options:**
- `base` - Fast, basic accuracy (~74MB)
- `small` - **Default**, good balance (~244MB)
- `medium` - Better accuracy, requires more RAM (~769MB)
- `large` - Best accuracy, GPU recommended (~1550MB)

### Frontend Configuration

**Environment Variables (.env):**
```bash
# Backend API URL
REACT_APP_BACKEND_URL=http://localhost:8000

# Optional debug mode
REACT_APP_DEBUG=true
```

## 🔐 Authentication (Future Integration)

The application includes placeholders for Firebase authentication. To integrate:

### Backend (main.py)
```python
# Add Firebase Admin SDK verification
from firebase_admin import auth

@app.post("/stt")
async def speech_to_text(
    file: UploadFile = File(...),
    authorization: str = Header(None)
):
    # Verify Firebase ID token
    if authorization and authorization.startswith('Bearer '):
        token = authorization.split(' ')[1]
        try:
            decoded_token = auth.verify_id_token(token)
            user_id = decoded_token['uid']
            # Use user_id for logging/tracking
        except Exception:
            raise HTTPException(401, "Invalid auth token")
```

### Frontend (AudioRecorder.jsx)
```javascript
// Add Firebase authentication
import { getAuth, onAuthStateChanged } from 'firebase/auth'

// Include auth token in requests
const idToken = await user.getIdToken()
headers.Authorization = `Bearer ${idToken}`
```

## 🚀 Performance & Production

### Performance Considerations

**Backend:**
- Use GPU acceleration for medium/large models
- Implement request rate limiting
- Add Redis caching for repeated requests
- Use async processing for large files

**Frontend:**
- Enable service worker for caching
- Implement code splitting
- Optimize bundle size with tree shaking
- Use CDN for static assets

### Production Checklist

- [ ] **Security**: Enable HTTPS and CORS restrictions
- [ ] **Authentication**: Integrate Firebase Auth
- [ ] **Monitoring**: Add application monitoring (DataDog, New Relic)
- [ ] **Logging**: Implement structured logging
- [ ] **Scaling**: Configure load balancing
- [ ] **Database**: Add user data persistence
- [ ] **Backup**: Implement backup strategies
- [ ] **CI/CD**: Setup automated deployment

### Deployment Options

**Cloud Platforms:**
- **AWS**: ECS + ALB + RDS
- **GCP**: Cloud Run + Cloud SQL
- **Azure**: Container Instances + SQL Database
- **Heroku**: Dyno + Postgres (simple deployment)

**Self-hosted:**
- Docker Swarm
- Kubernetes
- Traditional VPS with nginx

## 🛠️ Development

### Development Setup

```bash
# Install pre-commit hooks
pip install pre-commit
pre-commit install

# Format code
black backend/
prettier --write frontend/src/

# Run linting
flake8 backend/
npm run lint --prefix frontend/
```

### Adding Features

1. **New API Endpoint**: Add to `backend/main.py`
2. **Frontend Component**: Add to `frontend/src/components/`
3. **Styling**: Update `frontend/src/styles.css`
4. **Documentation**: Update relevant README files

## 🐛 Troubleshooting

### Common Issues

**1. Whisper Model Download Fails**
```bash
# Pre-download model
python -c "import whisper; whisper.load_model('small')"
```

**2. Microphone Permission Denied**
- Ensure HTTPS in production (localhost works for development)
- Check browser permissions settings
- Try different browser

**3. Backend Connection Failed**
```bash
# Check backend is running
curl http://localhost:8000/health

# Check CORS configuration
curl -H "Origin: http://localhost:3000" http://localhost:8000/health
```

**4. Docker Issues**
```bash
# Clean Docker cache
docker system prune -a

# Rebuild containers
docker-compose build --no-cache
```

### Debug Mode

**Backend Debugging:**
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
uvicorn main:app --reload --log-level debug
```

**Frontend Debugging:**
```bash
# Enable React debug mode
export REACT_APP_DEBUG=true
npm start
```

## 📊 Monitoring & Analytics

### Application Metrics
- Request latency (transcription time)
- Error rates by endpoint
- Audio file sizes and formats
- User session duration

### Business Metrics  
- Daily active users
- Transcription accuracy feedback
- Feature usage patterns
- Performance benchmarks

## 📄 License

MIT License - See [LICENSE](LICENSE) file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For questions and support:
- Create an issue in this repository
- Check the troubleshooting section
- Review API documentation at `/docs`

---

**Built with ❤️ for the AI interview revolution**