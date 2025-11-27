"""
Firestore Service for Interview Session Management

This module handles all Firestore database operations for:
1. Creating new interview sessions
2. Updating session state with Q&A turns
3. Fetching session data
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter

logger = logging.getLogger(__name__)

# Global Firestore client (initialized in main.py lifespan)
db: Optional[firestore.Client] = None


def initialize_firestore():
    """
    Initialize Firebase Admin SDK and Firestore client
    Should be called during FastAPI app startup
    """
    global db
    
    try:
        # Check if already initialized
        firebase_admin.get_app()
        logger.info("Firebase already initialized")
    except ValueError:
        # Initialize Firebase Admin SDK
        cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        
        if cred_path and os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
            logger.info(f"Firebase initialized with credentials from {cred_path}")
        else:
            # For development: use application default credentials or mock
            logger.warning("GOOGLE_APPLICATION_CREDENTIALS not set, using default credentials")
            try:
                firebase_admin.initialize_app()
            except Exception as e:
                logger.error(f"Failed to initialize Firebase: {e}")
                logger.warning("Firestore will operate in mock mode")
                db = None
                return
    
    db = firestore.client()
    logger.info("Firestore client initialized successfully")


def create_interview_session(
    user_id: str,
    mode: str,
    first_question: str,
    first_difficulty: int,
    first_category: str
) -> Dict[str, Any]:
    """
    Create a new interview session in Firestore
    
    Args:
        user_id: Firebase user ID
        mode: Interview mode ("technical", "hr", "mixed")
        first_question: The first generated question
        first_difficulty: Difficulty level (1-5)
        first_category: Category/topic of first question
    
    Returns:
        Dictionary with session data including session_id
    """
    if db is None:
        logger.warning("Firestore not initialized, using mock session")
        from uuid import uuid4
        mock_session_id = str(uuid4())
        return {
            "session_id": mock_session_id,
            "user_id": user_id,
            "mode": mode,
            "current_question": first_question,
            "current_difficulty_level": first_difficulty,
            "current_category": first_category,
            "scores": {
                "technical": 0.0,
                "communication": 0.0,
                "confidence": 0.0,
                "overall": 0.0
            },
            "num_questions_asked": 1,
            "status": "ongoing",
            "history": [],
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
    
    try:
        # Create session document
        session_ref = db.collection("interview_sessions").document()
        session_id = session_ref.id
        
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "mode": mode,
            "current_question": first_question,
            "current_difficulty_level": first_difficulty,
            "current_category": first_category,
            "scores": {
                "technical": 0.0,
                "communication": 0.0,
                "confidence": 0.0,
                "overall": 0.0
            },
            "num_questions_asked": 1,
            "status": "ongoing",
            "history": [],  # Will store list of Q&A turns
            "created_at": firestore.SERVER_TIMESTAMP,
            "updated_at": firestore.SERVER_TIMESTAMP
        }
        
        session_ref.set(session_data)
        logger.info(f"Created interview session {session_id} for user {user_id}")
        
        # Convert timestamps for response
        session_data["created_at"] = datetime.utcnow().isoformat()
        session_data["updated_at"] = datetime.utcnow().isoformat()
        
        return session_data
        
    except Exception as e:
        logger.error(f"Failed to create session in Firestore: {e}")
        raise


def get_interview_session(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch an interview session from Firestore
    
    Args:
        session_id: The session ID to fetch
    
    Returns:
        Session data dictionary or None if not found
    """
    if db is None:
        logger.warning("Firestore not initialized, returning mock session")
        return {
            "session_id": session_id,
            "user_id": "demo-user",
            "mode": "technical",
            "current_question": "Mock question",
            "current_difficulty_level": 3,
            "current_category": "Mock",
            "scores": {"technical": 0, "communication": 0, "confidence": 0, "overall": 0},
            "num_questions_asked": 1,
            "status": "ongoing",
            "history": [],
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
    
    try:
        session_ref = db.collection("interview_sessions").document(session_id)
        session_doc = session_ref.get()
        
        if not session_doc.exists:
            logger.warning(f"Session {session_id} not found")
            return None
        
        session_data = session_doc.to_dict()
        
        # Convert Firestore timestamps to ISO strings
        if "created_at" in session_data and session_data["created_at"]:
            session_data["created_at"] = session_data["created_at"].isoformat()
        if "updated_at" in session_data and session_data["updated_at"]:
            session_data["updated_at"] = session_data["updated_at"].isoformat()
        
        return session_data
        
    except Exception as e:
        logger.error(f"Failed to fetch session {session_id}: {e}")
        raise


def update_session_with_answer(
    session_id: str,
    question: str,
    answer: str,
    difficulty_level: int,
    category: str,
    technical_score: int,
    communication_score: int,
    confidence_score: int,
    overall_score: int,
    feedback: str,
    next_question: str,
    next_difficulty: int,
    next_category: str
) -> Dict[str, Any]:
    """
    Update session with a new Q&A turn and evaluation
    
    Args:
        session_id: Session to update
        question: The question that was asked
        answer: User's answer transcript
        difficulty_level: Difficulty of the question asked
        category: Category of the question
        technical_score: Technical evaluation (0-10)
        communication_score: Communication evaluation (0-10)
        confidence_score: Confidence evaluation (0-10)
        overall_score: Overall evaluation (0-10)
        feedback: Textual feedback
        next_question: The next question to ask
        next_difficulty: Difficulty level for next question
        next_category: Category for next question
    
    Returns:
        Updated session data
    """
    if db is None:
        logger.warning("Firestore not initialized, using mock update")
        session = get_interview_session(session_id)
        if session:
            session["num_questions_asked"] += 1
            session["current_question"] = next_question
            session["current_difficulty_level"] = next_difficulty
            session["current_category"] = next_category
            session["updated_at"] = datetime.utcnow().isoformat()
        return session
    
    try:
        session_ref = db.collection("interview_sessions").document(session_id)
        session_doc = session_ref.get()
        
        if not session_doc.exists:
            raise ValueError(f"Session {session_id} not found")
        
        session_data = session_doc.to_dict()
        
        # Create turn record
        turn_record = {
            "question": question,
            "answer": answer,
            "difficulty_level": difficulty_level,
            "category": category,
            "technical_score": technical_score,
            "communication_score": communication_score,
            "confidence_score": confidence_score,
            "overall_score": overall_score,
            "feedback": feedback,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Calculate running average scores
        history = session_data.get("history", [])
        history.append(turn_record)
        
        num_turns = len(history)
        
        # Calculate average scores across all turns
        avg_technical = sum(t["technical_score"] for t in history) / num_turns
        avg_communication = sum(t["communication_score"] for t in history) / num_turns
        avg_confidence = sum(t["confidence_score"] for t in history) / num_turns
        avg_overall = sum(t["overall_score"] for t in history) / num_turns
        
        # Update session
        update_data = {
            "current_question": next_question,
            "current_difficulty_level": next_difficulty,
            "current_category": next_category,
            "scores": {
                "technical": round(avg_technical, 2),
                "communication": round(avg_communication, 2),
                "confidence": round(avg_confidence, 2),
                "overall": round(avg_overall, 2)
            },
            "num_questions_asked": session_data.get("num_questions_asked", 0) + 1,
            "history": history,
            "updated_at": firestore.SERVER_TIMESTAMP
        }
        
        logger.info(f"Updating session {session_id}: difficulty {difficulty_level} -> {next_difficulty}, questions asked: {update_data['num_questions_asked']}")
        
        session_ref.update(update_data)
        logger.info(f"Updated session {session_id} with new Q&A turn")
        
        # Fetch updated session
        updated_session = session_ref.get().to_dict()
        
        # Convert timestamps
        if "created_at" in updated_session and updated_session["created_at"]:
            updated_session["created_at"] = updated_session["created_at"].isoformat()
        if "updated_at" in updated_session and updated_session["updated_at"]:
            updated_session["updated_at"] = updated_session["updated_at"].isoformat()
        
        return updated_session
        
    except Exception as e:
        logger.error(f"Failed to update session {session_id}: {e}")
        raise


def complete_interview_session(session_id: str) -> Dict[str, Any]:
    """
    Mark an interview session as completed
    
    Args:
        session_id: Session to complete
    
    Returns:
        Updated session data
    """
    if db is None:
        logger.warning("Firestore not initialized, using mock completion")
        session = get_interview_session(session_id)
        if session:
            session["status"] = "completed"
            session["updated_at"] = datetime.utcnow().isoformat()
        return session
    
    try:
        session_ref = db.collection("interview_sessions").document(session_id)
        session_ref.update({
            "status": "completed",
            "updated_at": firestore.SERVER_TIMESTAMP
        })
        
        logger.info(f"Marked session {session_id} as completed")
        return get_interview_session(session_id)
        
    except Exception as e:
        logger.error(f"Failed to complete session {session_id}: {e}")
        raise
