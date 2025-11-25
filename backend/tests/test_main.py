"""
Test suite for AI Voice Interview Backend
"""

import pytest
import tempfile
import os
from pathlib import Path
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Import the FastAPI app
from main import app

client = TestClient(app)


class TestHealthEndpoints:
    """Test health and status endpoints"""
    
    def test_root_endpoint(self):
        """Test root endpoint returns healthy status"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "status" in data
        assert data["status"] == "healthy"
    
    def test_health_endpoint(self):
        """Test detailed health endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "whisper_model_loaded" in data
        assert "version" in data


class TestSTTEndpoint:
    """Test speech-to-text endpoint"""
    
    def test_stt_missing_file(self):
        """Test STT endpoint with missing file"""
        response = client.post("/stt")
        assert response.status_code == 422  # Validation error
    
    def test_stt_unsupported_format(self):
        """Test STT endpoint with unsupported file format"""
        # Create a dummy text file
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
            temp_file.write(b"This is not audio")
            temp_file_path = temp_file.name
        
        try:
            with open(temp_file_path, 'rb') as f:
                files = {"file": ("test.txt", f, "text/plain")}
                response = client.post("/stt", files=files)
            
            assert response.status_code == 400
            data = response.json()
            assert "Unsupported audio format" in data["detail"]
        
        finally:
            os.unlink(temp_file_path)
    
    @patch('main.whisper_model')
    def test_stt_successful_transcription(self, mock_model):
        """Test successful audio transcription"""
        # Mock Whisper model response
        mock_result = {
            "text": "Hello, this is a test transcription.",
            "language": "en",
            "segments": [{"end": 3.5}]
        }
        mock_model.transcribe.return_value = mock_result
        
        # Create a dummy audio file (content doesn't matter for mock)
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            # Write some dummy audio data
            temp_file.write(b"RIFF" + b"\x00" * 100)  # Minimal WAV header
            temp_file_path = temp_file.name
        
        try:
            with open(temp_file_path, 'rb') as f:
                files = {"file": ("test.wav", f, "audio/wav")}
                response = client.post("/stt", files=files)
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify response structure
            assert "request_id" in data
            assert "transcript" in data
            assert "language" in data
            assert "duration_seconds" in data
            assert "time_ms" in data
            
            # Verify response values
            assert data["transcript"] == "Hello, this is a test transcription."
            assert data["language"] == "en"
            assert data["duration_seconds"] == 3.5
            assert isinstance(data["time_ms"], int)
            
        finally:
            os.unlink(temp_file_path)
    
    def test_stt_large_file(self):
        """Test STT endpoint with oversized file"""
        # Create a file larger than 15MB
        large_content = b"0" * (16 * 1024 * 1024)  # 16MB
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(large_content)
            temp_file_path = temp_file.name
        
        try:
            with open(temp_file_path, 'rb') as f:
                files = {"file": ("large.wav", f, "audio/wav")}
                response = client.post("/stt", files=files)
            
            assert response.status_code == 413
            data = response.json()
            assert "File size exceeds 15MB" in data["detail"]
        
        finally:
            os.unlink(temp_file_path)
    
    @patch('main.whisper_model')
    def test_stt_transcription_error(self, mock_model):
        """Test STT endpoint with transcription error"""
        # Mock Whisper model to raise an exception
        mock_model.transcribe.side_effect = Exception("Transcription failed")
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b"RIFF" + b"\x00" * 100)
            temp_file_path = temp_file.name
        
        try:
            with open(temp_file_path, 'rb') as f:
                files = {"file": ("test.wav", f, "audio/wav")}
                response = client.post("/stt", files=files)
            
            assert response.status_code == 500
            data = response.json()
            assert "request_id" in data["detail"]
            assert "message" in data["detail"]
        
        finally:
            os.unlink(temp_file_path)


class TestAudioFormats:
    """Test various audio format support"""
    
    @patch('main.whisper_model')
    @pytest.mark.parametrize("content_type,extension", [
        ("audio/webm", ".webm"),
        ("audio/wav", ".wav"),
        ("audio/mpeg", ".mp3"),
        ("audio/mp4", ".mp4"),
        ("audio/x-wav", ".wav"),
    ])
    def test_supported_audio_formats(self, mock_model, content_type, extension):
        """Test that all supported audio formats are accepted"""
        mock_result = {
            "text": "Test transcription",
            "language": "en", 
            "segments": [{"end": 2.0}]
        }
        mock_model.transcribe.return_value = mock_result
        
        with tempfile.NamedTemporaryFile(suffix=extension, delete=False) as temp_file:
            temp_file.write(b"dummy audio data")
            temp_file_path = temp_file.name
        
        try:
            with open(temp_file_path, 'rb') as f:
                files = {"file": (f"test{extension}", f, content_type)}
                response = client.post("/stt", files=files)
            
            assert response.status_code == 200
            data = response.json()
            assert data["transcript"] == "Test transcription"
        
        finally:
            os.unlink(temp_file_path)


class TestErrorHandling:
    """Test error handling and edge cases"""
    
    def test_malformed_request(self):
        """Test malformed request handling"""
        response = client.post("/stt", data={"not_file": "invalid"})
        assert response.status_code == 422
    
    @patch('main.whisper_model', None)
    def test_model_not_loaded(self):
        """Test behavior when Whisper model is not loaded"""
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b"dummy audio")
            temp_file_path = temp_file.name
        
        try:
            with open(temp_file_path, 'rb') as f:
                files = {"file": ("test.wav", f, "audio/wav")}
                response = client.post("/stt", files=files)
            
            # Should return 500 due to model not being available
            assert response.status_code == 500
        
        finally:
            os.unlink(temp_file_path)


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])