import React, { useState, useRef, useCallback } from 'react';
import '../Interview.css';

const InterviewScreen = () => {
  // State management
  const [mode, setMode] = useState('technical');
  const [difficulty, setDifficulty] = useState('medium');
  const [sessionId, setSessionId] = useState(null);
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [previousDifficulty, setPreviousDifficulty] = useState(null);
  const [userAnswer, setUserAnswer] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [evaluation, setEvaluation] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState(null);
  const [questionNumber, setQuestionNumber] = useState(0);

  // Audio recording state
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  
  // Refs for recording
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const streamRef = useRef(null);
  const recordingTimerRef = useRef(null);
  const audioPlayerRef = useRef(null);


  const API_BASE_URL = 'http://localhost:8000';

  // Auto-play question when it changes
  React.useEffect(() => {
    if (currentQuestion && sessionId) {
      playQuestionAndStartRecording();
    }
  }, [currentQuestion?.text, sessionId]);

  // Play TTS and auto-start recording after completion
  const playQuestionAndStartRecording = async () => {
    if (!currentQuestion) return;

    try {
      const response = await fetch(`${API_BASE_URL}/tts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          text: currentQuestion.text
        })
      });

      if (response.ok) {
        const data = await response.json();
        const audioUrl = data.audio_url.startsWith('http') 
          ? data.audio_url 
          : `${API_BASE_URL}${data.audio_url}`;
        
        // Create and play audio
        const audio = new Audio(audioUrl);
        audioPlayerRef.current = audio;
        
        // When audio finishes, auto-start recording
        audio.onended = () => {
          console.log('Question audio finished, auto-starting recording...');
          handleStartRecording();
        };

        audio.onerror = (err) => {
          console.error('Audio playback failed:', err);
          setError('Audio playback failed. Click "Start Recording Answer" manually.');
        };

        await audio.play();
        console.log('Playing question audio...');
      } else {
        const errorData = await response.json();
        console.error('TTS request failed:', errorData.detail);
        setError(`TTS failed: ${errorData.detail}. Click "Start Recording Answer" manually.`);
      }
    } catch (err) {
      console.error('TTS error:', err);
      setError('TTS service unavailable. Click "Start Recording Answer" manually.');
    }
  };

  // Start interview session
  const handleStartInterview = async () => {
    setIsLoading(true);
    setError(null);
    setUserAnswer('');

    try {
      const response = await fetch(`${API_BASE_URL}/interview/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: 'demo-user-123', // Hardcoded for Day 3
          mode: mode,
          difficulty: difficulty
        })
      });

      if (!response.ok) {
        throw new Error(`Failed to start interview: ${response.statusText}`);
      }

      const data = await response.json();
      setSessionId(data.session_id);
      setCurrentQuestion(data.question);
      setQuestionNumber(1);
      setHistory([]);
      setEvaluation(null);

    } catch (err) {
      setError(err.message || 'Could not reach server');
      console.error('Start interview error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  // Submit answer
  const handleSubmitAnswer = async () => {
    if (!userAnswer.trim()) {
      setError('Please provide an answer before submitting');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_URL}/interview/answer`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: sessionId,
          transcript: userAnswer
        })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || `Failed to submit answer: ${response.statusText}`);
      }

      const data = await response.json();

      // Add to history with difficulty info
      const newHistoryItem = {
        questionNumber: questionNumber,
        question: currentQuestion.text,
        answer: userAnswer,
        difficulty: currentQuestion.difficulty_level,
        nextDifficulty: data.next_question.difficulty_level,
        ...data.evaluation
      };
      setHistory([...history, newHistoryItem]);

      // Track difficulty change
      setPreviousDifficulty(currentQuestion.difficulty_level);

      // Update state with evaluation and next question
      setEvaluation(data.evaluation);
      setCurrentQuestion(data.next_question);
      setQuestionNumber(questionNumber + 1);
      setUserAnswer(''); // Clear answer field
      
      console.log(`Difficulty change: ${currentQuestion.difficulty_level} -> ${data.next_question.difficulty_level}`);
      
      // Note: The useEffect will automatically play the next question and start recording

    } catch (err) {
      setError(err.message || 'Could not reach server');
      console.error('Submit answer error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  // --- Audio Recording Functions ---

  const handleStartRecording = useCallback(async () => {
    try {
      setError(null);
      setUserAnswer('');
      setRecordingTime(0);

      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000,  // Whisper works best with 16kHz
          channelCount: 1     // Mono audio
        } 
      });
      
      streamRef.current = stream;
      audioChunksRef.current = [];

      // Try different mime types for better compatibility
      let mimeType = 'audio/webm;codecs=opus';
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = 'audio/webm';
      }
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = 'audio/mp4';
      }
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = '';  // Use default
      }

      console.log('Using mime type:', mimeType);
      const options = mimeType ? { mimeType } : {};
      const mediaRecorder = new MediaRecorder(stream, options);
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          console.log('Audio chunk received, size:', event.data.size);
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        console.log('Total audio chunks:', audioChunksRef.current.length);
        const audioBlob = new Blob(audioChunksRef.current, { type: mimeType || 'audio/webm' });
        console.log('Final audio blob size:', audioBlob.size);
        
        if (audioBlob.size < 1000) {
          setError('Recording too short or empty. Please speak for at least 2 seconds.');
          setIsTranscribing(false);
        } else {
          handleTranscribeAudio(audioBlob);
        }
        
        if (streamRef.current) {
          streamRef.current.getTracks().forEach(track => track.stop());
          streamRef.current = null;
        }
      };

      mediaRecorder.start();
      setIsRecording(true);
      console.log('Recording started');

      recordingTimerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 0.1);
      }, 100);

    } catch (err) {
      console.error('Error starting recording:', err);
      let message = `Recording failed: ${err.message}`;
      if (err.name === 'NotAllowedError') {
        message = 'Microphone permission denied. Please allow microphone access and try again.';
      } else if (err.name === 'NotFoundError') {
        message = 'No microphone found. Please connect a microphone and try again.';
      }
      setError(message);
    }
  }, []);

  const handleStopRecording = useCallback(() => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current);
        recordingTimerRef.current = null;
      }
    }
  }, [isRecording]);

  const handleTranscribeAudio = useCallback(async (audioBlob) => {
    if (!audioBlob) {
      console.error('No audio blob provided');
      return;
    }

    console.log('Starting transcription, blob size:', audioBlob.size);
    console.log('Blob type:', audioBlob.type);
    setIsTranscribing(true);
    setError(null);

    try {
      const formData = new FormData();
      
      // Determine file extension based on blob type
      let filename = 'recording.webm';
      if (audioBlob.type.includes('mp4')) {
        filename = 'recording.mp4';
      } else if (audioBlob.type.includes('mpeg') || audioBlob.type.includes('mp3')) {
        filename = 'recording.mp3';
      } else if (audioBlob.type.includes('wav')) {
        filename = 'recording.wav';
      }
      
      console.log('Sending file as:', filename);
      formData.append('file', audioBlob, filename);

      console.log('Sending audio to backend for transcription...');
      const response = await fetch(`${API_BASE_URL}/stt`, {
        method: 'POST',
        body: formData,
      });

      console.log('Transcription response status:', response.status);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server error: ${response.status}`);
      }

      const result = await response.json();
      console.log('Transcription result:', result);
      
      if (result.transcript) {
        if (result.transcript.trim().length === 0) {
          throw new Error('Transcription returned empty text. Please speak louder or check your microphone.');
        }
        setUserAnswer(result.transcript);
        console.log('Transcript set successfully:', result.transcript);
      } else {
        console.error('Full response:', result);
        throw new Error('No transcript field in response. Backend may have failed to process audio.');
      }

    } catch (err) {
      console.error('Error transcribing audio:', err);
      setError(`Transcription failed: ${err.message}`);
    } finally {
      setIsTranscribing(false);
    }
  }, [API_BASE_URL]);


  // Play TTS
  const handlePlayQuestion = async () => {
    if (!currentQuestion) return;

    try {
      const response = await fetch(`${API_BASE_URL}/tts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          text: currentQuestion.text
        })
      });

      if (response.ok) {
        const data = await response.json();
        console.log('TTS audio URL:', data.audio_url);
        
        // Construct full URL
        const audioUrl = data.audio_url.startsWith('http') 
          ? data.audio_url 
          : `${API_BASE_URL}${data.audio_url}`;
        
        // Play audio
        const audio = new Audio(audioUrl);
        audio.play().catch(err => {
          console.error('Audio playback failed:', err);
          setError('Audio playback failed. The audio file might be corrupt or inaccessible.');
        });
      } else {
        const errorData = await response.json();
        const errorMessage = errorData.detail || `TTS generation failed: ${response.statusText}`;
        console.error('TTS request failed:', errorMessage);
        setError(errorMessage);
      }
    } catch (err) {
      console.error('TTS error:', err);
      setError('TTS service unavailable');
    }
  };

  // Get badge color based on score
  const getBadgeColor = (score) => {
    if (score >= 7) return 'badge-green';
    if (score >= 4) return 'badge-yellow';
    return 'badge-red';
  };

  return (
    <div className="interview-container">
      <h1>🎤 AI Voice Interview System</h1>

      {/* Error display */}
      {error && (
        <div className="error-message">
          ⚠️ {error}
        </div>
      )}

      {/* Setup section (shown when no session active) */}
      {!sessionId && (
        <div className="setup-section">
          <div className="form-group">
            <label>Interview Mode:</label>
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="technical">Technical</option>
              <option value="hr">HR / Behavioral</option>
              <option value="mixed">Mixed</option>
            </select>
          </div>

          <div className="form-group">
            <label>Difficulty Level:</label>
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </div>

          <button 
            className="btn-primary" 
            onClick={handleStartInterview}
            disabled={isLoading}
          >
            {isLoading ? 'Starting...' : 'Start Interview'}
          </button>
        </div>
      )}

      {/* Interview session (shown after session started) */}
      {sessionId && currentQuestion && (
        <>
          <div className="session-info">
            <p><strong>Session ID:</strong> {sessionId}</p>
            <p><strong>Mode:</strong> {mode} | <strong>Question #{questionNumber}</strong></p>
          </div>

          {/* Current question card */}
          <div className="question-card">
            <div className="question-header">
              <h2>Current Question</h2>
              <button 
                className="btn-icon" 
                onClick={handlePlayQuestion}
                title="Play question (TTS)"
              >
                🔊
              </button>
            </div>
            <p className="question-text">{currentQuestion.text}</p>
            <div className="question-meta">
              <span className={`badge ${
                currentQuestion.difficulty_level === 1 ? 'badge-green' :
                currentQuestion.difficulty_level === 2 ? 'badge-blue' :
                currentQuestion.difficulty_level === 3 ? 'badge-yellow' :
                currentQuestion.difficulty_level === 4 ? 'badge-orange' :
                'badge-red'
              }`}>
                🎯 Difficulty: {currentQuestion.difficulty_level}/5
                {currentQuestion.difficulty_level === 1 && ' (Easy)'}
                {currentQuestion.difficulty_level === 2 && ' (Easy-Medium)'}
                {currentQuestion.difficulty_level === 3 && ' (Medium)'}
                {currentQuestion.difficulty_level === 4 && ' (Medium-Hard)'}
                {currentQuestion.difficulty_level === 5 && ' (Hard)'}
              </span>
              <span className="badge badge-purple">
                📚 {currentQuestion.category}
              </span>
            </div>
          </div>

          {/* Answer input */}
          <div className="answer-section">
            <label>Your Answer:</label>
            
            <div className="recording-controls">
              {!isRecording ? (
                <button 
                  className="btn-record-start"
                  onClick={handleStartRecording} 
                  disabled={isLoading || isTranscribing}
                >
                  Start Recording Answer
                </button>
              ) : (
                <button 
                  className="btn-record-stop"
                  onClick={handleStopRecording} 
                  disabled={isLoading}
                >
                  Stop Recording ({recordingTime.toFixed(1)}s)
                </button>
              )}
            </div>

            {isTranscribing && <div className="loading-text">Transcribing your answer...</div>}
            
            {userAnswer && (
              <div className="transcript-display">
                <p><strong>Your transcribed answer:</strong></p>
                <blockquote className="transcript-text">"{userAnswer}"</blockquote>
              </div>
            )}

            <button 
              className="btn-primary" 
              onClick={handleSubmitAnswer}
              disabled={isLoading || !userAnswer || !userAnswer.trim() || isRecording || isTranscribing}
            >
              {isLoading ? 'Evaluating...' : 'Submit Answer'}
            </button>
          </div>

          {/* Evaluation display */}
          {evaluation && (
            <div className="evaluation-card">
              <h3>Evaluation for Question #{questionNumber - 1}</h3>
              <div className="scores-grid">
                <div className="score-item">
                  <span className={`score-badge ${getBadgeColor(evaluation.technical_score)}`}>
                    {evaluation.technical_score.toFixed(1)}
                  </span>
                  <p>Technical</p>
                </div>
                <div className="score-item">
                  <span className={`score-badge ${getBadgeColor(evaluation.communication_score)}`}>
                    {evaluation.communication_score.toFixed(1)}
                  </span>
                  <p>Communication</p>
                </div>
                <div className="score-item">
                  <span className={`score-badge ${getBadgeColor(evaluation.confidence_score)}`}>
                    {evaluation.confidence_score.toFixed(1)}
                  </span>
                  <p>Confidence</p>
                </div>
                <div className="score-item">
                  <span className={`score-badge ${getBadgeColor(evaluation.overall_score)}`}>
                    {evaluation.overall_score.toFixed(1)}
                  </span>
                  <p>Overall</p>
                </div>
              </div>
              {previousDifficulty && currentQuestion && (
                <div className="difficulty-change">
                  {previousDifficulty < currentQuestion.difficulty_level && (
                    <p className="difficulty-up">
                      📈 Difficulty increased: Level {previousDifficulty} → Level {currentQuestion.difficulty_level} (Great job!)
                    </p>
                  )}
                  {previousDifficulty > currentQuestion.difficulty_level && (
                    <p className="difficulty-down">
                      📉 Difficulty decreased: Level {previousDifficulty} → Level {currentQuestion.difficulty_level} (Keep trying!)
                    </p>
                  )}
                  {previousDifficulty === currentQuestion.difficulty_level && (
                    <p className="difficulty-same">
                      ➡️ Difficulty maintained at Level {currentQuestion.difficulty_level}
                    </p>
                  )}
                </div>
              )}
              <div className="feedback-section">
                <h4>Feedback:</h4>
                <p>{evaluation.feedback}</p>
              </div>
            </div>
          )}

          {/* History section */}
          {history.length > 0 && (
            <div className="history-section">
              <h2>Interview History</h2>
              {history.map((item, index) => (
                <div key={index} className="history-item">
                  <h4>Q{item.questionNumber}: {item.question}</h4>
                  {item.difficulty && (
                    <p style={{fontSize: '13px', color: '#666'}}>
                      📊 Difficulty: Level {item.difficulty}/5
                      {item.nextDifficulty && item.nextDifficulty !== item.difficulty && (
                        <span> → Level {item.nextDifficulty}/5 
                          {item.nextDifficulty > item.difficulty ? ' ⬆️' : ' ⬇️'}
                        </span>
                      )}
                    </p>
                  )}
                  <p><strong>Your Answer:</strong> {item.answer}</p>
                  <div className="scores-grid">
                    <div className="score-item">
                      <span className={`score-badge ${getBadgeColor(item.technical_score)}`}>
                        {item.technical_score.toFixed(1)}
                      </span>
                      <p>Technical</p>
                    </div>
                    <div className="score-item">
                      <span className={`score-badge ${getBadgeColor(item.communication_score)}`}>
                        {item.communication_score.toFixed(1)}
                      </span>
                      <p>Communication</p>
                    </div>
                    <div className="score-item">
                      <span className={`score-badge ${getBadgeColor(item.confidence_score)}`}>
                        {item.confidence_score.toFixed(1)}
                      </span>
                      <p>Confidence</p>
                    </div>
                    <div className="score-item">
                      <span className={`score-badge ${getBadgeColor(item.overall_score)}`}>
                        {item.overall_score.toFixed(1)}
                      </span>
                      <p>Overall</p>
                    </div>
                  </div>
                  <p><strong>Feedback:</strong> {item.feedback}</p>
                </div>
              )).reverse()}
            </div>
          )}
        </>
      )}
    </div>
  );
};

export default InterviewScreen;
