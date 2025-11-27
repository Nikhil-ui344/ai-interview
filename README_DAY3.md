# AI Voice Interview - Day 3 Implementation

## 🎯 Day 3 Features: Conversational AI Interviewer

This implementation adds a **full conversational interview engine** powered by LLMs with:

- **AI Question Generation**: Adaptive difficulty based on candidate performance
- **Answer Evaluation**: Technical, Communication, and Confidence scoring (0-10 scale)
- **Session Management**: Firestore-backed interview sessions with full history
- **Multiple Interview Modes**: Technical, HR/Behavioral, and Mixed
- **Real-time Feedback**: Instant evaluation with next question generation

---

## 🏗️ Architecture

### Backend Stack
- **FastAPI**: REST API with async endpoints
- **OpenAI Whisper**: Speech-to-text transcription (from Day 1-2)
- **Hugging Face LLMs**: Question generation and answer evaluation
  - Supports: Mistral-7B, Llama-3, or any HF Inference API model
- **Firebase Firestore**: Session persistence and history tracking
- **Firebase Auth**: (Ready for integration - currently using demo user)

### Frontend Stack
- **React 18**: Component-based UI
- **Fetch API**: Backend communication
- **CSS3**: Custom styling with responsive design

---

## 📁 Project Structure

```
ai-voice-interview/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── models.py                 # Pydantic request/response models
│   │   ├── interview_router.py       # Interview endpoints
│   │   └── services/
│   │       ├── llm.py                # LLM wrapper (HF API)
│   │       └── firestore.py          # Firebase/Firestore integration
│   ├── main.py                       # FastAPI app + STT endpoint
│   ├── requirements.txt
│   ├── .env.example
│   └── tests/
│       └── test_main.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AudioRecorder.jsx     # STT demo component
│   │   │   └── InterviewScreen.jsx   # AI Interview UI
│   │   ├── App.jsx
│   │   ├── Interview.css
│   │   └── styles.css
│   └── package.json
└── README.md
```

---

## 🚀 Setup Instructions

### Prerequisites
- Python 3.10+
- Node.js 16+
- FFmpeg (for audio processing)
- Firebase Project with Firestore enabled
- Hugging Face API key (free tier available)

### Backend Setup

1. **Navigate to backend directory**:
   ```bash
   cd backend
   ```

2. **Create and activate virtual environment**:
   ```bash
   python -m venv venv
   # Windows
   .\venv\Scripts\activate
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add:
   - `HF_API_KEY`: Your Hugging Face API key ([Get one here](https://huggingface.co/settings/tokens))
   - `GOOGLE_APPLICATION_CREDENTIALS`: Path to Firebase service account JSON
   - Optional: `LLM_MODEL_NAME` (default: mistralai/Mistral-7B-Instruct-v0.2)

5. **Firebase Setup**:
   - Go to [Firebase Console](https://console.firebase.google.com/)
   - Create a new project or use existing
   - Enable **Firestore Database**
   - Go to Project Settings → Service Accounts
   - Generate new private key (downloads JSON file)
   - Save JSON file and update `GOOGLE_APPLICATION_CREDENTIALS` in `.env`

6. **Run backend server**:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

   Backend will be available at: `http://localhost:8000`
   API docs at: `http://localhost:8000/docs`

### Frontend Setup

1. **Navigate to frontend directory**:
   ```bash
   cd frontend
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Start development server**:
   ```bash
   npm start
   ```

   Frontend will open at: `http://localhost:3000`

---

## 📡 API Endpoints

### Interview Endpoints

#### `POST /interview/start`
Start a new interview session.

**Request**:
```json
{
  "user_id": "demo-user-123",
  "mode": "technical",
  "difficulty": "medium"
}
```

**Response**:
```json
{
  "session_id": "uuid-here",
  "question": {
    "text": "Explain how binary search works...",
    "difficulty_level": 3,
    "category": "Algorithms"
  }
}
```

#### `POST /interview/answer`
Submit an answer and get evaluation + next question.

**Request**:
```json
{
  "session_id": "uuid-here",
  "transcript": "Binary search is an efficient algorithm..."
}
```

**Response**:
```json
{
  "evaluation": {
    "technical_score": 8,
    "communication_score": 7,
    "confidence_score": 7,
    "overall_score": 7,
    "feedback": "Good explanation of the algorithm..."
  },
  "next_question": {
    "text": "What is the time complexity...",
    "difficulty_level": 4,
    "category": "Algorithms"
  }
}
```

#### `GET /interview/session/{session_id}`
Fetch complete session state including history.

#### `POST /tts`
Convert text to speech (stub implementation).

**Request**:
```json
{
  "text": "What is your favorite programming language?"
}
```

**Response**:
```json
{
  "audio_url": "/static/audio/tts-abc123.mp3"
}
```

### STT Endpoint (Day 1-2)

#### `POST /stt`
Speech-to-text transcription using Whisper.

---

## 🎮 Usage

### Starting an Interview

1. Open `http://localhost:3000`
2. Click **"AI Interview"** tab
3. Select:
   - **Interview Mode**: Technical / HR / Mixed
   - **Difficulty**: Easy / Medium / Hard
4. Click **"Start Interview"**
5. First question appears

### Answering Questions

1. Type your answer in the text area (or use STT integration)
2. Click **"Submit Answer"**
3. View evaluation scores:
   - 🟢 Green (7-10): Excellent
   - 🟡 Yellow (4-6): Good
   - 🔴 Red (0-3): Needs improvement
4. Read feedback
5. Next question appears automatically

### Interview History

- Scroll down to see all previous Q&A pairs
- View scores for each turn
- Track difficulty progression

---

## 🧠 LLM Integration

### Supported Models

The system uses **Hugging Face Inference API** and supports:
- **Mistral-7B-Instruct** (default, recommended)
- **Meta-Llama-3-8B-Instruct**
- **Zephyr-7B-Beta**
- Any HF model with text-generation capability

### Fallback Behavior

If LLM API is unavailable or `HF_API_KEY` is not set:
- System uses **rule-based fallback questions**
- Basic heuristic evaluation (answer length-based scoring)
- Interview can still function for testing

### Prompt Engineering

Located in `backend/app/services/llm.py`:
- **First Question Prompt**: Mode-aware, difficulty-scaled
- **Evaluation Prompt**: Structured JSON output with scores + feedback
- **Adaptive Logic**: Increases/decreases difficulty based on performance

---

## 🗄️ Firestore Schema

### Collection: `interview_sessions`

```javascript
{
  session_id: "uuid",
  user_id: "firebase-uid",
  mode: "technical" | "hr" | "mixed",
  current_question: "question text",
  current_difficulty_level: 1-5,
  current_category: "DSA",
  scores: {
    technical: 7.5,
    communication: 6.8,
    confidence: 7.2,
    overall: 7.1
  },
  num_questions_asked: 5,
  status: "ongoing" | "completed",
  history: [
    {
      question: "...",
      answer: "...",
      difficulty_level: 3,
      category: "Algorithms",
      technical_score: 8,
      communication_score: 7,
      confidence_score: 7,
      overall_score: 7,
      feedback: "...",
      timestamp: "2025-11-26T..."
    }
  ],
  created_at: Timestamp,
  updated_at: Timestamp
}
```

---

## 🔧 Configuration Options

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `HF_API_KEY` | Hugging Face API token | None (fallback mode) |
| `LLM_MODEL_NAME` | HF model identifier | `mistralai/Mistral-7B-Instruct-v0.2` |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to Firebase JSON key | None (mock mode) |
| `ELEVENLABS_API_KEY` | ElevenLabs TTS API key | None (stub TTS) |

### Interview Modes

- **Technical**: DSA, System Design, Coding, Databases
- **HR**: Behavioral questions, team dynamics, career goals
- **Mixed**: Alternates between technical and behavioral

### Difficulty Levels

- **Easy** (1-2): Entry-level, basic concepts
- **Medium** (3): Mid-level, standard interview questions
- **Hard** (4-5): Senior-level, advanced topics

---

## 🧪 Testing

### Backend Tests

```bash
cd backend
pytest tests/ -v
```

### Manual Testing

1. Test STT: Use **"STT Demo"** tab to record audio
2. Test Interview: Use **"AI Interview"** tab
3. Check Firestore: Verify session documents created
4. Check logs: Review backend terminal for LLM calls

---

## 🐛 Troubleshooting

### LLM not generating questions
- ✅ Check `HF_API_KEY` in `.env`
- ✅ Verify model name is correct
- ✅ Check backend logs for API errors
- System will use fallback questions if LLM fails

### Firestore errors
- ✅ Verify `GOOGLE_APPLICATION_CREDENTIALS` path
- ✅ Check Firebase project has Firestore enabled
- ✅ Verify service account has Firestore permissions
- System operates in mock mode if Firebase unavailable

### Frontend can't reach backend
- ✅ Ensure backend is running on port 8000
- ✅ Check CORS settings in `main.py`
- ✅ Verify proxy in `package.json`: `"proxy": "http://localhost:8000"`

---

## 🚧 Future Enhancements

- [ ] Real-time STT integration with InterviewScreen
- [ ] ElevenLabs TTS voice synthesis
- [ ] Firebase Authentication integration
- [ ] Video recording with emotion detection
- [ ] Multi-language support
- [ ] Interview analytics dashboard
- [ ] Resume parsing and personalized questions
- [ ] Code execution sandbox for coding questions

---

## 📄 License

MIT License - See LICENSE file

---

## 👤 Author

AI Voice Interview System - Day 3 Implementation
Built with FastAPI, React, Whisper, and LLMs
