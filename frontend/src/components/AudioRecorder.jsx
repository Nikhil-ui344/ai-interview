import React, { useState, useRef, useCallback } from 'react';

const AudioRecorder = () => {
  // State management
  const [isRecording, setIsRecording] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [transcript, setTranscript] = useState(null);
  const [error, setError] = useState(null);
  const [audioBlob, setAudioBlob] = useState(null);
  const [recordingTime, setRecordingTime] = useState(0);
  const [uploadLatency, setUploadLatency] = useState(null);
  
  // Refs
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const streamRef = useRef(null);
  const recordingTimerRef = useRef(null);

  // Backend configuration
  const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';

  // Start recording
  const startRecording = useCallback(async () => {
    try {
      setError(null);
      setTranscript(null);
      setAudioBlob(null);
      setRecordingTime(0);

      // Request microphone permission
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 44100
        } 
      });
      
      streamRef.current = stream;
      audioChunksRef.current = [];

      // Create MediaRecorder
      const mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/wav';
      const mediaRecorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = mediaRecorder;

      // Handle data available
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      // Handle recording stop
      mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: mimeType });
        setAudioBlob(audioBlob);
        
        // Clean up stream
        if (streamRef.current) {
          streamRef.current.getTracks().forEach(track => track.stop());
          streamRef.current = null;
        }
      };

      // Start recording
      mediaRecorder.start(100); // Collect data every 100ms
      setIsRecording(true);

      // Start timer
      recordingTimerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 0.1);
      }, 100);

    } catch (err) {
      console.error('Error starting recording:', err);
      if (err.name === 'NotAllowedError') {
        setError('Microphone permission denied. Please allow microphone access and try again.');
      } else if (err.name === 'NotFoundError') {
        setError('No microphone found. Please connect a microphone and try again.');
      } else {
        setError(`Recording failed: ${err.message}`);
      }
    }
  }, []);

  // Stop recording
  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      
      // Clear timer
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current);
        recordingTimerRef.current = null;
      }
    }
  }, [isRecording]);

  // Upload and transcribe audio
  const uploadAudio = useCallback(async () => {
    if (!audioBlob) {
      setError('No audio recorded. Please record audio first.');
      return;
    }

    setIsUploading(true);
    setError(null);
    setUploadLatency(null);
    
    const uploadStartTime = Date.now();

    try {
      // TODO: Add Firebase auth token here
      // const authToken = await getFirebaseAuthToken();
      
      const formData = new FormData();
      formData.append('file', audioBlob, 'recording.webm');

      const response = await fetch(`${BACKEND_URL}/stt`, {
        method: 'POST',
        body: formData,
        // TODO: Add authorization header
        // headers: {
        //   'Authorization': `Bearer ${authToken}`
        // }
      });

      const uploadEndTime = Date.now();
      setUploadLatency(uploadEndTime - uploadStartTime);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server error: ${response.status}`);
      }

      const result = await response.json();
      setTranscript(result);

    } catch (err) {
      console.error('Error uploading audio:', err);
      if (err.name === 'TypeError' && err.message.includes('fetch')) {
        setError('Cannot connect to backend server. Please ensure the backend is running on port 8000.');
      } else {
        setError(`Upload failed: ${err.message}`);
      }
    } finally {
      setIsUploading(false);
    }
  }, [audioBlob, BACKEND_URL]);

  // Reset all state
  const reset = useCallback(() => {
    setTranscript(null);
    setError(null);
    setAudioBlob(null);
    setRecordingTime(0);
    setUploadLatency(null);
    if (isRecording) {
      stopRecording();
    }
  }, [isRecording, stopRecording]);

  // Format time display
  const formatTime = (seconds) => {
    return `${seconds.toFixed(1)}s`;
  };

  return (
    <div className="audio-recorder">
      <div className="recorder-header">
        <h2>🎤 AI Voice Interview - Speech to Text Demo</h2>
        <p className="instructions">
          Click "Start Recording" and speak for 5-10 seconds. 
          Try saying: <em>"Hello, this is a sample test for Whisper transcription."</em>
        </p>
      </div>

      <div className="recorder-controls">
        <div className="recording-status">
          {isRecording && (
            <div className="recording-indicator">
              <span className="recording-dot"></span>
              Recording: {formatTime(recordingTime)}
            </div>
          )}
        </div>

        <div className="control-buttons">
          {!isRecording ? (
            <button 
              onClick={startRecording} 
              className="btn btn-start"
              disabled={isUploading}
            >
              🔴 Start Recording
            </button>
          ) : (
            <button 
              onClick={stopRecording} 
              className="btn btn-stop"
            >
              ⏹️ Stop Recording
            </button>
          )}

          {audioBlob && !isRecording && (
            <button 
              onClick={uploadAudio} 
              className="btn btn-upload"
              disabled={isUploading}
            >
              {isUploading ? '⏳ Processing...' : '📤 Transcribe Audio'}
            </button>
          )}

          {(transcript || error || audioBlob) && (
            <button 
              onClick={reset} 
              className="btn btn-reset"
              disabled={isRecording || isUploading}
            >
              🔄 Reset
            </button>
          )}
        </div>
      </div>

      {/* Audio playback */}
      {audioBlob && (
        <div className="audio-playback">
          <h3>Recorded Audio:</h3>
          <audio 
            controls 
            src={URL.createObjectURL(audioBlob)}
            className="audio-player"
          >
            Your browser does not support audio playback.
          </audio>
          <p className="audio-info">
            Duration: {formatTime(recordingTime)} | 
            Size: {(audioBlob.size / 1024).toFixed(1)} KB
          </p>
        </div>
      )}

      {/* Loading state */}
      {isUploading && (
        <div className="loading-state">
          <div className="spinner"></div>
          <p>Transcribing your audio with AI...</p>
        </div>
      )}

      {/* Error display */}
      {error && (
        <div className="error-display">
          <h3>❌ Error</h3>
          <p>{error}</p>
          <button onClick={reset} className="btn btn-retry">
            Try Again
          </button>
        </div>
      )}

      {/* Transcript display */}
      {transcript && (
        <div className="transcript-display">
          <h3>✅ Transcription Result</h3>
          <div className="transcript-content">
            <blockquote>"{transcript.transcript}"</blockquote>
          </div>
          
          <div className="transcript-metadata">
            <div className="metadata-grid">
              <div className="metadata-item">
                <strong>Language:</strong> {transcript.language}
              </div>
              <div className="metadata-item">
                <strong>Duration:</strong> {transcript.duration_seconds}s
              </div>
              <div className="metadata-item">
                <strong>Processing Time:</strong> {transcript.time_ms}ms
              </div>
              {uploadLatency && (
                <div className="metadata-item">
                  <strong>Upload Latency:</strong> {uploadLatency}ms
                </div>
              )}
              <div className="metadata-item">
                <strong>Request ID:</strong> 
                <code>{transcript.request_id}</code>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Debug info */}
      <div className="debug-info">
        <details>
          <summary>🔧 Technical Details</summary>
          <div className="debug-content">
            <p><strong>Backend URL:</strong> {BACKEND_URL}</p>
            <p><strong>Browser Support:</strong></p>
            <ul>
              <li>MediaRecorder: {MediaRecorder ? '✅' : '❌'}</li>
              <li>WebM Support: {MediaRecorder.isTypeSupported('audio/webm') ? '✅' : '❌'}</li>
              <li>WAV Support: {MediaRecorder.isTypeSupported('audio/wav') ? '✅' : '❌'}</li>
            </ul>
            <p><em>Note: This is a demo application. In production, authentication would be required.</em></p>
          </div>
        </details>
      </div>
    </div>
  );
};

export default AudioRecorder;