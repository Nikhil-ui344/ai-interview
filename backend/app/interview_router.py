"""
Interview Router - Endpoints for AI Interview System

Handles interview session management, question generation, and answer evaluation
"""

import logging
import uuid
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any

from app.models import (
    StartInterviewRequest,
    StartInterviewResponse,
    AnswerRequest,
    AnswerResponse,
    SessionResponse,
    QuestionResponse,
    EvaluationScores,
    TTSRequest,
    TTSResponse
)
from app.services import llm, firestore

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/interview", tags=["interview"])


# Difficulty mapping
DIFFICULTY_MAP = {
    "easy": 2,
    "medium": 3,
    "hard": 4
}


@router.post("/start", response_model=StartInterviewResponse, status_code=status.HTTP_201_CREATED)
async def start_interview(request: StartInterviewRequest):
    """
    Start a new interview session
    
    Creates a new session in Firestore and generates the first question
    using the LLM based on the selected mode and difficulty.
    """
    try:
        request_id = str(uuid.uuid4())[:8]
        logger.info(f"[{request_id}] Starting interview - user={request.user_id}, mode={request.mode}, difficulty={request.difficulty}")
        
        # Map difficulty string to numeric level
        difficulty_level = DIFFICULTY_MAP.get(request.difficulty, 3)
        
        # Generate first question using LLM
        first_question = llm.generate_first_question(
            mode=request.mode,
            difficulty_level=difficulty_level
        )
        
        # Create session in Firestore
        session_data = firestore.create_interview_session(
            user_id=request.user_id,
            mode=request.mode,
            first_question=first_question.question,
            first_difficulty=first_question.difficulty_level,
            first_category=first_question.category
        )
        
        logger.info(f"[{request_id}] Created session {session_data['session_id']}")
        
        return StartInterviewResponse(
            session_id=session_data["session_id"],
            question=QuestionResponse(
                text=first_question.question,
                difficulty_level=first_question.difficulty_level,
                category=first_question.category
            )
        )
        
    except Exception as e:
        logger.error(f"[{request_id}] Failed to start interview: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start interview: {str(e)}"
        )


@router.post("/answer", response_model=AnswerResponse)
async def submit_answer(request: AnswerRequest):
    """
    Submit an answer and get evaluation + next question
    
    Evaluates the user's answer using LLM, updates session in Firestore,
    and returns scores, feedback, and the next adaptive question.
    """
    try:
        request_id = str(uuid.uuid4())[:8]
        logger.info(f"[{request_id}] Submitting answer for session {request.session_id}")
        
        # Fetch session from Firestore
        session = firestore.get_interview_session(request.session_id)
        
        if not session:
            logger.warning(f"[{request_id}] Session {request.session_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {request.session_id} not found"
            )
        
        if session.get("status") != "ongoing":
            logger.warning(f"[{request_id}] Session {request.session_id} is not ongoing (status={session.get('status')})")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Session is not ongoing (status: {session.get('status')})"
            )
        
        # Get current question and difficulty from session
        current_question = session["current_question"]
        current_difficulty = session["current_difficulty_level"]
        mode = session["mode"]
        
        logger.info(f"[{request_id}] Evaluating answer (mode={mode}, difficulty={current_difficulty})")
        
        # Evaluate answer and get next question from LLM
        evaluation = llm.evaluate_answer_and_next_question(
            mode=mode,
            current_question=current_question,
            user_answer=request.transcript,
            current_difficulty=current_difficulty
        )
        
        logger.info(f"[{request_id}] Evaluation complete - scores: tech={evaluation.technical_score}, comm={evaluation.communication_score}, conf={evaluation.confidence_score}, overall={evaluation.overall_score}")
        logger.info(f"[{request_id}] Difficulty adjustment: {current_difficulty} -> {evaluation.next_difficulty_level}")
        
        # Update session in Firestore
        updated_session = firestore.update_session_with_answer(
            session_id=request.session_id,
            question=current_question,
            answer=request.transcript,
            difficulty_level=current_difficulty,
            category=session.get("current_category", "General"),
            technical_score=evaluation.technical_score,
            communication_score=evaluation.communication_score,
            confidence_score=evaluation.confidence_score,
            overall_score=evaluation.overall_score,
            feedback=evaluation.feedback,
            next_question=evaluation.next_question,
            next_difficulty=evaluation.next_difficulty_level,
            next_category=evaluation.category
        )
        
        logger.info(f"[{request_id}] Updated session {request.session_id} with evaluation")
        
        return AnswerResponse(
            evaluation=EvaluationScores(
                technical_score=evaluation.technical_score,
                communication_score=evaluation.communication_score,
                confidence_score=evaluation.confidence_score,
                overall_score=evaluation.overall_score,
                feedback=evaluation.feedback
            ),
            next_question=QuestionResponse(
                text=evaluation.next_question,
                difficulty_level=evaluation.next_difficulty_level,
                category=evaluation.category
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{request_id}] Failed to submit answer: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process answer: {str(e)}"
        )


@router.get("/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """
    Get current session state
    
    Returns complete session data including history, scores, and current question.
    Useful for debugging and dashboard views.
    """
    try:
        logger.info(f"Fetching session {session_id}")
        
        session = firestore.get_interview_session(session_id)
        
        if not session:
            logger.warning(f"Session {session_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )
        
        return SessionResponse(**session)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch session {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch session: {str(e)}"
        )


# TTS Router
tts_router = APIRouter(prefix="/tts", tags=["tts"])

import os
import requests as http_requests

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # Default: Rachel voice


@tts_router.post("", response_model=TTSResponse)
async def text_to_speech(request: TTSRequest):
    """
    Convert text to speech using ElevenLabs API
    
    Generates audio from text and returns either:
    - ElevenLabs audio URL (if API key configured)
    - Stub URL (if no API key)
    """
    try:
        request_id = str(uuid.uuid4())[:8]
        logger.info(f"[{request_id}] TTS request for text: {request.text[:50]}...")
        
        # Check if ElevenLabs API key is configured
        if not ELEVENLABS_API_KEY:
            logger.warning(f"[{request_id}] ELEVENLABS_API_KEY not set, returning stub URL")
            audio_url = f"/static/audio/tts-{request_id}.mp3"
            return TTSResponse(audio_url=audio_url)
        
        # Call ElevenLabs API
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
        
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": ELEVENLABS_API_KEY
        }
        
        data = {
            "text": request.text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }
        
        logger.info(f"[{request_id}] Calling ElevenLabs API...")
        response = http_requests.post(url, json=data, headers=headers, timeout=30)
        
        if response.status_code != 200:
            error_detail = f"ElevenLabs API error: {response.status_code} - {response.text}"
            logger.error(f"[{request_id}] {error_detail}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"TTS service failed: {error_detail}"
            )
        
        # Save audio file temporarily
        import tempfile
        from pathlib import Path
        
        # Create audio directory if it doesn't exist
        audio_dir = Path("static/audio")
        audio_dir.mkdir(parents=True, exist_ok=True)
        
        # Save audio file
        audio_filename = f"tts-{request_id}.mp3"
        audio_path = audio_dir / audio_filename
        
        with open(audio_path, "wb") as f:
            f.write(response.content)
        
        audio_url = f"/static/audio/{audio_filename}"
        logger.info(f"[{request_id}] Generated TTS audio: {audio_url}")
        
        return TTSResponse(audio_url=audio_url)
        
    except http_requests.exceptions.Timeout:
        logger.error(f"[{request_id}] ElevenLabs API timeout")
        audio_url = f"/static/audio/tts-{request_id}.mp3"
        return TTSResponse(audio_url=audio_url)
    except Exception as e:
        logger.error(f"[{request_id}] TTS failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"TTS generation failed: {str(e)}"
        )
