"""
AI Voice-Based Mock Interview Backend
FastAPI server with Whisper integration for speech-to-text transcription
"""

import os
import uuid
import time
import logging
import tempfile
from pathlib import Path
from typing import Dict, Any
from contextlib import asynccontextmanager

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

import whisper
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global Whisper model - load once on startup
whisper_model = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan events"""
    global whisper_model
    # Startup
    try:
        logger.info("Loading Whisper model 'small'...")
        whisper_model = whisper.load_model("small")
        logger.info("Whisper model loaded successfully")
        
        # Initialize Firebase/Firestore
        logger.info("Initializing Firebase...")
        from app.services.firestore import initialize_firestore
        initialize_firestore()
        logger.info("Firebase initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}")
        raise RuntimeError(f"Application initialization failed: {e}")
    
    yield
    
    # Shutdown - cleanup if needed
    logger.info("Application shutting down...")

# Initialize FastAPI app
app = FastAPI(
    title="AI Voice Interview Backend",
    description="Speech-to-text API using OpenAI Whisper + AI Interview Engine",
    version="2.0.0",
    lifespan=lifespan
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For demo only - restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include interview router
from app.interview_router import router as interview_router, tts_router
app.include_router(interview_router)
app.include_router(tts_router)

# Mount static files directory for TTS audio
static_dir = Path("static")
static_dir.mkdir(exist_ok=True)
(static_dir / "audio").mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Supported audio formats
SUPPORTED_FORMATS = {
    "audio/webm", "audio/webm;codecs=opus", "audio/wav", "audio/mpeg", "audio/mp3",
    "audio/mp4", "audio/x-wav", "audio/wave", "application/octet-stream"
}

# Maximum file size (15MB)
MAX_FILE_SIZE = 15 * 1024 * 1024

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "AI Voice Interview Backend is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Health check with model status"""
    return {
        "status": "healthy",
        "whisper_model_loaded": whisper_model is not None,
        "version": "1.0.0"
    }

@app.post("/stt")
async def speech_to_text(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Speech-to-text endpoint using Whisper
    
    Args:
        file: Audio file upload (webm, wav, mp3, etc.)
    
    Returns:
        JSON with transcript, language, duration, and metadata
    """
    request_id = str(uuid.uuid4())
    start_time = time.time()
    
    logger.info(f"[{request_id}] STT request started - filename: {file.filename}")
    
    # Validate file presence
    if not file:
        raise HTTPException(status_code=400, detail="file field is required")
    
    # Validate content type
    if file.content_type not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported audio format. Supported: {', '.join(SUPPORTED_FORMATS)}"
        )
    
    # Read file and check size
    try:
        file_content = await file.read()
        file_size = len(file_content)
        
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413, 
                detail="File size exceeds 15MB limit"
            )
        
        logger.info(f"[{request_id}] File size: {file_size} bytes")
        
    except Exception as e:
        logger.error(f"[{request_id}] Error reading file: {e}")
        raise HTTPException(status_code=400, detail="Error reading uploaded file")
    
    # Create temporary file for processing
    temp_file_path = None
    try:
        # Determine file extension
        file_ext = Path(file.filename).suffix if file.filename else '.wav'
        if not file_ext:
            file_ext = '.wav'
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as temp_file:
            temp_file.write(file_content)
            temp_file_path = temp_file.name
        
        logger.info(f"[{request_id}] Saved to temp file: {temp_file_path}")
        
        # Transcribe with Whisper
        transcribe_start = time.time()
        
        # TODO: Add Firebase auth token verification here
        # Expected: Authorization: Bearer <firebase_id_token>
        # Verify token and extract user info before proceeding
        
        result = whisper_model.transcribe(
            temp_file_path,
            language='en',  # Can be auto-detected by removing this
            fp16=False,  # Set to True if using GPU
            temperature=0.0,  # For more deterministic results
            word_timestamps=True,  # Enable word-level timestamps
            condition_on_previous_text=True,  # Better context understanding
            no_speech_threshold=0.3,  # Lower threshold to catch more speech
            logprob_threshold=-0.5,  # Capture more uncertain words (fillers)
            compression_ratio_threshold=1.8,  # Less aggressive filtering
        )
        
        transcribe_end = time.time()
        transcribe_time = transcribe_end - transcribe_start
        
        # Extract results
        transcript = result["text"].strip()
        detected_language = result.get("language", "en")
        
        # Validate transcript
        if not transcript or len(transcript) == 0:
            logger.warning(f"[{request_id}] Empty transcript detected. Audio may contain no speech.")
            raise HTTPException(
                status_code=400,
                detail="No speech detected in audio. Please ensure you are speaking clearly into the microphone."
            )
        
        # Calculate duration from segments
        segments = result.get("segments", [])
        duration_seconds = 0.0
        if segments:
            duration_seconds = segments[-1]["end"]
        
        logger.info(f"[{request_id}] Transcription completed in {transcribe_time:.2f}s")
        logger.info(f"[{request_id}] Transcript: {transcript[:100]}...")
        
    except FileNotFoundError as e:
        logger.error(f"[{request_id}] FFmpeg not found: {e}")
        raise HTTPException(
            status_code=500, 
            detail="FFmpeg is required but not installed. Please install FFmpeg: https://ffmpeg.org/download.html"
        )
    except Exception as e:
        logger.error(f"[{request_id}] Transcription failed: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"Transcription failed: {str(e)}"
        )
    
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                logger.info(f"[{request_id}] Cleaned up temp file")
            except Exception as e:
                logger.warning(f"[{request_id}] Failed to clean temp file: {e}")
    
    # Calculate total processing time
    end_time = time.time()
    total_time_ms = int((end_time - start_time) * 1000)
    
    # Prepare response
    response = {
        "request_id": request_id,
        "transcript": transcript,
        "language": detected_language,
        "duration_seconds": round(duration_seconds, 2),
        "time_ms": total_time_ms
    }
    
    logger.info(f"[{request_id}] Request completed in {total_time_ms}ms")
    
    return response

# TODO: WebSocket endpoint for streaming transcription (future enhancement)
# @app.websocket("/stt-stream")
# async def websocket_stt(websocket: WebSocket):
#     """WebSocket endpoint for real-time transcription streaming"""
#     pass

if __name__ == "__main__":
    uvicorn.run(
        "main:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=True,
        log_level="info"
    )