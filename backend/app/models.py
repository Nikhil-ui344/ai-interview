"""
Pydantic Models for AI Voice Interview API

Request and response models for all interview endpoints
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class InterviewMode(str, Enum):
    """Interview mode options"""
    TECHNICAL = "technical"
    HR = "hr"
    MIXED = "mixed"


class DifficultyLevel(str, Enum):
    """Difficulty level options"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


# ---------- START INTERVIEW ----------

class StartInterviewRequest(BaseModel):
    """Request to start a new interview session"""
    user_id: str = Field(..., description="Firebase user ID")
    mode: InterviewMode = Field(..., description="Interview mode: technical, hr, or mixed")
    difficulty: Optional[DifficultyLevel] = Field(
        default=DifficultyLevel.MEDIUM,
        description="Initial difficulty level"
    )


class QuestionResponse(BaseModel):
    """Question object returned to frontend"""
    text: str = Field(..., description="The question text")
    difficulty_level: int = Field(..., ge=1, le=5, description="Difficulty level 1-5")
    category: str = Field(..., description="Topic category")


class StartInterviewResponse(BaseModel):
    """Response after starting an interview"""
    session_id: str = Field(..., description="Unique session identifier")
    question: QuestionResponse = Field(..., description="First interview question")


# ---------- SUBMIT ANSWER ----------

class AnswerRequest(BaseModel):
    """Request to submit an answer"""
    session_id: str = Field(..., description="Session ID")
    transcript: str = Field(..., description="User's answer as transcript text")


class EvaluationScores(BaseModel):
    """Evaluation scores for an answer"""
    technical_score: int = Field(..., ge=0, le=10, description="Technical accuracy (0-10)")
    communication_score: int = Field(..., ge=0, le=10, description="Communication clarity (0-10)")
    confidence_score: int = Field(..., ge=0, le=10, description="Confidence level (0-10)")
    overall_score: int = Field(..., ge=0, le=10, description="Overall score (0-10)")
    feedback: str = Field(..., description="Textual feedback for the answer")


class AnswerResponse(BaseModel):
    """Response after submitting an answer"""
    evaluation: EvaluationScores = Field(..., description="Scores and feedback")
    next_question: QuestionResponse = Field(..., description="Next interview question")


# ---------- SESSION STATE ----------

class TurnHistory(BaseModel):
    """Single Q&A turn in interview history"""
    question: str
    answer: str
    difficulty_level: int
    category: str
    technical_score: int
    communication_score: int
    confidence_score: int
    overall_score: int
    feedback: str
    timestamp: str


class SessionScores(BaseModel):
    """Aggregate session scores"""
    technical: float
    communication: float
    confidence: float
    overall: float


class SessionResponse(BaseModel):
    """Complete session state"""
    session_id: str
    user_id: str
    mode: str
    current_question: str
    current_difficulty_level: int
    current_category: str
    scores: SessionScores
    num_questions_asked: int
    status: str
    history: List[TurnHistory]
    created_at: str
    updated_at: str


# ---------- TTS ----------

class TTSRequest(BaseModel):
    """Request to synthesize text to speech"""
    text: str = Field(..., description="Text to convert to speech")


class TTSResponse(BaseModel):
    """Response with audio URL"""
    audio_url: str = Field(..., description="URL to the generated audio file")
