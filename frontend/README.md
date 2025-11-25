# AI Voice Interview Frontend

React application providing an intuitive interface for recording audio and displaying speech-to-text transcriptions.

## Features

- 🎤 **Audio Recording** - Browser-based recording with MediaRecorder API
- 📤 **File Upload** - Seamless audio upload to backend API
- 📝 **Transcript Display** - Real-time transcription results
- 🎵 **Audio Playback** - Preview recorded audio before transcription
- 📱 **Responsive Design** - Works on desktop and mobile devices
- 🔄 **Error Handling** - Friendly error messages and retry options
- 🎨 **Modern UI** - Clean, professional interface with CSS animations

## Quick Start

### Local Development

1. **Install Dependencies**
   ```bash
   npm install
   ```

2. **Start Development Server**
   ```bash
   npm start
   ```

3. **Open Browser**
   ```
   http://localhost:3000
   ```

### Build for Production

```bash
# Create production build
npm run build

# Serve static files
npx serve -s build -l 3000
```

## Usage Instructions

### Recording Audio

1. **Click "Start Recording"** - Grant microphone permissions when prompted
2. **Speak Clearly** - Record 5-10 seconds of clear speech
   - Try: *"Hello, this is a sample test for Whisper transcription."*
3. **Click "Stop Recording"** - Audio will be saved locally
4. **Preview Audio** - Use the audio player to verify recording quality
5. **Click "Transcribe Audio"** - Upload and process with AI

### Testing the Demo

**Recommended Test Phrases:**
- "Hello, this is a sample test for Whisper transcription."
- "The quick brown fox jumps over the lazy dog."
- "I am testing the AI voice interview platform today."
- "This demo shows speech-to-text functionality using OpenAI Whisper."

### Expected Results

**Sample Response:**
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "transcript": "Hello, this is a sample test for Whisper transcription.",
  "language": "en",
  "duration_seconds": 5.2,
  "time_ms": 3456
}
```

## Browser Compatibility

### Supported Features
- ✅ Chrome 47+ (full support)
- ✅ Firefox 29+ (full support)
- ✅ Safari 14+ (full support)
- ✅ Edge 79+ (full support)

### Required Permissions
- **Microphone Access** - Required for audio recording
- **HTTPS** - Required for microphone in production (development works on localhost)

## Configuration

### Environment Variables

Create `.env` file in frontend directory:
```bash
# Backend API URL
REACT_APP_BACKEND_URL=http://localhost:8000

# Optional: Enable debug mode
REACT_APP_DEBUG=true
```

### Backend Connection

Default backend URL: `http://localhost:8000`

To change backend URL:
1. Update `REACT_APP_BACKEND_URL` in `.env`
2. Or modify `BACKEND_URL` in `AudioRecorder.jsx`

## Component Architecture

### AudioRecorder.jsx
Main component handling:
- Audio recording with MediaRecorder
- File upload to backend API
- State management for UI
- Error handling and loading states

### Key Features
```javascript
// Recording controls
const startRecording = () => { /* ... */ }
const stopRecording = () => { /* ... */ }

// Upload and transcription
const uploadAudio = () => { /* ... */ }

// State management
const [isRecording, setIsRecording] = useState(false)
const [transcript, setTranscript] = useState(null)
const [error, setError] = useState(null)
```

## Styling

### CSS Architecture
- **Modern CSS** - Flexbox, Grid, CSS Variables
- **Responsive Design** - Mobile-first approach
- **Animations** - Smooth transitions and loading states
- **Color Scheme** - Professional gradient background

### Key Classes
- `.audio-recorder` - Main container
- `.btn` - Button styling system
- `.transcript-display` - Results presentation
- `.loading-state` - Processing indicators

## Development

### Available Scripts

```bash
# Start development server
npm start

# Build for production
npm run build

# Run tests
npm test

# Analyze bundle size
npm run build && npx analyze
```

### Development Tools

**Recommended VS Code Extensions:**
- ES7+ React/Redux/React-Native snippets
- Prettier - Code formatter
- Auto Rename Tag
- Bracket Pair Colorizer

## Testing

### Manual Testing Checklist

1. **Permissions**
   - [ ] Microphone permission granted
   - [ ] Permission denied handled gracefully

2. **Recording**
   - [ ] Start/stop recording works
   - [ ] Recording timer displays correctly
   - [ ] Audio playback works after recording

3. **Upload**
   - [ ] Transcription request succeeds
   - [ ] Loading state shows during processing
   - [ ] Results display correctly

4. **Error Handling**
   - [ ] Backend offline shows error
   - [ ] Invalid audio file handled
   - [ ] Network errors display friendly message

5. **UI/UX**
   - [ ] Responsive on mobile devices
   - [ ] Animations smooth and performant
   - [ ] Accessibility features work

### Browser Testing

Test in multiple browsers:
```bash
# Chrome (recommended)
npm start

# Firefox
npm start

# Safari (macOS)
npm start

# Edge
npm start
```

## Authentication Integration

### Firebase Setup (Future Enhancement)

```javascript
// Add to AudioRecorder.jsx
import { getAuth, onAuthStateChanged } from 'firebase/auth'

const auth = getAuth()
const [user, setUser] = useState(null)

useEffect(() => {
  const unsubscribe = onAuthStateChanged(auth, (user) => {
    setUser(user)
  })
  return unsubscribe
}, [])

// In uploadAudio function
if (user) {
  const idToken = await user.getIdToken()
  headers.Authorization = `Bearer ${idToken}`
}
```

## Troubleshooting

### Common Issues

1. **Microphone Not Working**
   - Check browser permissions
   - Ensure HTTPS in production
   - Try different browser

2. **Backend Connection Failed**
   - Verify backend is running on port 8000
   - Check CORS configuration
   - Confirm network connectivity

3. **Recording Quality Poor**
   - Check microphone setup
   - Reduce background noise
   - Speak closer to microphone

4. **Upload Fails**
   - Check file size (15MB limit)
   - Verify audio format supported
   - Check network connection

### Debug Mode

Enable debug logging:
```bash
# Set environment variable
export REACT_APP_DEBUG=true

# View browser console for detailed logs
```

## Performance Optimization

### Bundle Size
Current bundle size: ~200KB (gzipped)

**Optimization strategies:**
- Code splitting with React.lazy()
- Tree shaking unused imports
- Image optimization
- Service worker for caching

### Memory Management
- Cleanup audio streams after recording
- Revoke object URLs after use
- Clear intervals and timeouts

## Deployment

### Static Hosting

**Netlify/Vercel:**
```bash
# Build and deploy
npm run build
# Deploy build/ directory
```

**GitHub Pages:**
```bash
npm install --save-dev gh-pages

# Add to package.json scripts
"homepage": "https://username.github.io/repository",
"deploy": "gh-pages -d build"

npm run deploy
```

### Environment Variables

**Production .env:**
```bash
REACT_APP_BACKEND_URL=https://api.yourapp.com
REACT_APP_FIREBASE_API_KEY=your-key
REACT_APP_FIREBASE_AUTH_DOMAIN=yourapp.firebaseapp.com
```

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/new-feature`)
3. Commit changes (`git commit -am 'Add new feature'`)
4. Push to branch (`git push origin feature/new-feature`)
5. Create Pull Request

## License

MIT License - See LICENSE file for details.