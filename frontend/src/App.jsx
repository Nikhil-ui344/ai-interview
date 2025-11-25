import React from 'react';
import AudioRecorder from './components/AudioRecorder';
import './styles.css';

function App() {
  return (
    <div className="App">
      <header className="app-header">
        <h1>🎙️ AI Voice Interview Platform</h1>
        <p>Powered by OpenAI Whisper & FastAPI</p>
      </header>
      
      <main className="app-main">
        <AudioRecorder />
      </main>
      
      <footer className="app-footer">
        <p>
          Demo Application | 
          <a href="http://localhost:8000" target="_blank" rel="noopener noreferrer">
            Backend API
          </a> | 
          <a href="http://localhost:8000/docs" target="_blank" rel="noopener noreferrer">
            API Documentation
          </a>
        </p>
      </footer>
    </div>
  );
}

export default App;