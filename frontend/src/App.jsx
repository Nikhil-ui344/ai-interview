import React, { useState } from 'react';
import AudioRecorder from './components/AudioRecorder';
import InterviewScreen from './components/InterviewScreen';
import './styles.css';

function App() {
  const [currentView, setCurrentView] = useState('interview'); // 'interview' or 'stt'

  return (
    <div className="App">
      <header className="app-header">
        <h1>🎙️ AI Voice Interview Platform</h1>
        <p>Powered by OpenAI Whisper, FastAPI & LLM</p>
        
        {/* View Toggle */}
        <div className="view-toggle">
          <button 
            className={currentView === 'interview' ? 'active' : ''}
            onClick={() => setCurrentView('interview')}
          >
            AI Interview
          </button>
          <button 
            className={currentView === 'stt' ? 'active' : ''}
            onClick={() => setCurrentView('stt')}
          >
            STT Demo
          </button>
        </div>
      </header>
      
      <main className="app-main">
        {currentView === 'interview' ? (
          <InterviewScreen />
        ) : (
          <AudioRecorder />
        )}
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