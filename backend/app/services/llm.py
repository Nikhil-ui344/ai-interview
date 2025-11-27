"""
LLM Service for Interview Question Generation and Answer Evaluation

This module handles all interactions with the Language Model (LLM) for:
1. Generating first interview questions based on mode and difficulty
2. Evaluating user answers and generating next questions adaptively
"""

import os
import json
import logging
import requests
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Environment configuration
HF_API_KEY = os.getenv("HF_API_KEY", "")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "mistralai/Mistral-7B-Instruct-v0.2")
HF_API_URL = f"https://api-inference.huggingface.co/models/{LLM_MODEL_NAME}"


class FirstQuestionResponse(BaseModel):
    """Response model for first question generation"""
    question: str
    difficulty_level: int = Field(ge=1, le=5)
    category: str


class EvaluationResponse(BaseModel):
    """Response model for answer evaluation"""
    technical_score: int = Field(ge=0, le=10)
    communication_score: int = Field(ge=0, le=10)
    confidence_score: int = Field(ge=0, le=10)
    overall_score: int = Field(ge=0, le=10)
    feedback: str
    next_difficulty_level: int = Field(ge=1, le=5)
    next_question: str
    category: str


def _call_llm(prompt: str, max_tokens: int = 500, temperature: float = 0.7, retries: int = 2) -> Optional[str]:
    """
    Internal function to call Hugging Face Inference API with retry logic
    
    Args:
        prompt: The prompt text to send to the model
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature (0.0 to 1.0)
        retries: Number of retry attempts if model is loading
    
    Returns:
        Generated text or None if error
    """
    if not HF_API_KEY:
        logger.warning("HF_API_KEY not set, using fallback responses")
        return None
    
    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": max_tokens,
            "temperature": temperature,
            "return_full_text": False,
            "do_sample": True,
            "top_p": 0.9
        },
        "options": {
            "wait_for_model": True,
            "use_cache": False
        }
    }
    
    for attempt in range(retries + 1):
        try:
            logger.info(f"Calling HF API at {HF_API_URL} (attempt {attempt + 1}/{retries + 1})")
            response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=60)
            
            logger.info(f"HF API response status: {response.status_code}")
            
            if response.status_code == 503:
                error_data = response.json()
                if "loading" in str(error_data).lower() and attempt < retries:
                    import time
                    wait_time = error_data.get("estimated_time", 20)
                    logger.warning(f"Model is loading, waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                else:
                    logger.warning("Model loading timeout, using fallback")
                    return None
                
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"HF API raw response: {str(result)[:300]}...")
            
            if isinstance(result, list) and len(result) > 0:
                generated = result[0].get("generated_text", "")
                logger.info(f"✓ LLM generated {len(generated)} characters successfully")
                return generated
            elif isinstance(result, dict) and "generated_text" in result:
                generated = result["generated_text"]
                logger.info(f"✓ LLM generated {len(generated)} characters successfully")
                return generated
            
            logger.error(f"Unexpected LLM response format: {result}")
            return None
            
        except requests.exceptions.Timeout:
            logger.error(f"LLM request timeout (attempt {attempt + 1})")
            if attempt < retries:
                continue
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"LLM request failed: {e} (attempt {attempt + 1})")
            if attempt < retries:
                continue
            return None
        except Exception as e:
            logger.error(f"Unexpected error calling LLM: {e}")
            return None
    
    return None


def _parse_json_response(text: str) -> Optional[Dict[str, Any]]:
    """
    Parse JSON from LLM response, handling common formatting issues
    
    Args:
        text: Raw text response from LLM
    
    Returns:
        Parsed JSON dict or None if parsing fails
    """
    if not text:
        return None
    
    # Clean up the text
    text = text.strip()
    
    # Try to extract JSON from markdown code blocks
    if "```json" in text:
        try:
            json_start = text.index("```json") + 7
            json_end = text.index("```", json_start)
            text = text[json_start:json_end].strip()
        except ValueError:
            pass
    elif "```" in text:
        try:
            json_start = text.index("```") + 3
            json_end = text.index("```", json_start)
            text = text[json_start:json_end].strip()
        except ValueError:
            pass
    
    # Find JSON object bounds
    if "{" in text and "}" in text:
        try:
            start = text.index("{")
            # Find matching closing brace
            count = 0
            end = start
            for i in range(start, len(text)):
                if text[i] == "{":
                    count += 1
                elif text[i] == "}":
                    count -= 1
                    if count == 0:
                        end = i + 1
                        break
            text = text[start:end]
        except ValueError:
            pass
    
    # Try direct JSON parsing
    try:
        parsed = json.loads(text)
        logger.info(f"✓ Successfully parsed JSON response")
        return parsed
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON from LLM: {e}")
        logger.error(f"Text was: {text[:500]}")
        return None


def generate_first_question(mode: str, difficulty_level: int = 3) -> FirstQuestionResponse:
    """
    Generate the first interview question based on mode and difficulty
    
    Args:
        mode: Interview mode ("technical", "hr", or "mixed")
        difficulty_level: Difficulty level from 1 (easiest) to 5 (hardest)
    
    Returns:
        FirstQuestionResponse with generated question
    """
    # Map mode to interview focus
    mode_descriptions = {
        "technical": "software engineering technical concepts (algorithms, data structures, system design, coding)",
        "hr": "behavioral and HR topics (teamwork, conflict resolution, career goals, past experiences)",
        "mixed": "a mix of technical and behavioral topics"
    }
    
    mode_desc = mode_descriptions.get(mode, mode_descriptions["technical"])
    
    prompt = f"""[INST] You are an expert AI interviewer. Generate ONE interview question.

**Mode:** {mode}
**Difficulty:** {difficulty_level}/5 (1=very easy, 5=very hard)
**Focus:** {mode_desc}

**Output ONLY valid JSON:**
{{
  "question": "Your interview question here",
  "difficulty_level": {difficulty_level},
  "category": "Topic name"
}}
[/INST]"""
    
    logger.info(f"Generating first question for mode={mode}, difficulty={difficulty_level}")
    
    # Call LLM with retry
    response_text = _call_llm(prompt, max_tokens=300, temperature=0.7, retries=2)
    
    if response_text:
        parsed = _parse_json_response(response_text)
        if parsed:
            try:
                result = FirstQuestionResponse(**parsed)
                logger.info(f"✓ LLM generated question successfully: '{result.question[:50]}...'")
                return result
            except Exception as e:
                logger.error(f"Failed to validate LLM response: {e}")
                logger.warning("Falling back to predefined question")
        else:
            logger.warning("LLM returned unparseable response, falling back")
    else:
        logger.warning("LLM call failed, using fallback question")
    
    # Fallback questions if LLM fails
    logger.warning("Using fallback first question")
    fallback_questions = {
        "technical": {
            1: ("Explain what a variable is in programming.", "Basics"),
            2: ("What is the difference between a stack and a queue?", "Data Structures"),
            3: ("Explain how binary search works and its time complexity.", "Algorithms"),
            4: ("Design a URL shortener service like bit.ly. What are the key components?", "System Design"),
            5: ("Explain the CAP theorem and trade-offs in distributed systems.", "Distributed Systems")
        },
        "hr": {
            1: ("Tell me about yourself and your background.", "Introduction"),
            2: ("Describe a time when you worked on a team project.", "Teamwork"),
            3: ("Tell me about a challenging situation you faced and how you resolved it.", "Problem Solving"),
            4: ("Describe a time when you had to deal with conflicting priorities.", "Prioritization"),
            5: ("What are your long-term career goals and how does this role fit into them?", "Career Goals")
        },
        "mixed": {
            1: ("Tell me about a programming project you're proud of.", "General"),
            2: ("What is your favorite data structure and why?", "Technical + Personal"),
            3: ("Describe a time you had to learn a new technology quickly.", "Learning Ability"),
            4: ("How do you approach debugging complex issues in production?", "Problem Solving"),
            5: ("Explain a system you designed and the trade-offs you made.", "System Design")
        }
    }
    
    question_map = fallback_questions.get(mode, fallback_questions["technical"])
    question_text, category = question_map.get(difficulty_level, question_map[3])
    
    return FirstQuestionResponse(
        question=question_text,
        difficulty_level=difficulty_level,
        category=category
    )


def evaluate_answer_and_next_question(
    mode: str,
    current_question: str,
    user_answer: str,
    current_difficulty: int = 3
) -> EvaluationResponse:
    """
    Evaluate user's answer and generate the next question adaptively
    
    Args:
        mode: Interview mode ("technical", "hr", or "mixed")
        current_question: The question that was asked
        user_answer: User's transcript answer
        current_difficulty: Current difficulty level (1-5)
    
    Returns:
        EvaluationResponse with scores, feedback, and next question
    """
    prompt = f"""[INST] You are an expert AI interviewer. Evaluate this candidate's answer and generate the next question.

**Interview Mode:** {mode}
**Current Difficulty:** {current_difficulty}/5
**Question:** {current_question}
**Answer:** {user_answer}

**Instructions:**
1. Score the answer (0-10): technical_score, communication_score, confidence_score, overall_score
2. Write 1-2 sentence feedback
3. Set next_difficulty_level (1-5):
   - INCREASE (+1) if answer shows strong knowledge
   - DECREASE (-1) if answer is weak/confused
   - KEEP SAME if answer is adequate
4. Generate next question for the new difficulty

**Output ONLY valid JSON:**
{{
  "technical_score": 7,
  "communication_score": 8,
  "confidence_score": 6,
  "overall_score": 7,
  "feedback": "Brief feedback here",
  "next_difficulty_level": 3,
  "next_question": "Your next question",
  "category": "Category name"
}}
[/INST]"""
    
    logger.info(f"Evaluating answer for question: {current_question[:50]}...")
    
    # Call LLM with retry
    response_text = _call_llm(prompt, max_tokens=600, temperature=0.7, retries=2)
    
    if response_text:
        parsed = _parse_json_response(response_text)
        if parsed:
            try:
                result = EvaluationResponse(**parsed)
                logger.info(f"✓ LLM evaluation successful: tech={result.technical_score}, overall={result.overall_score}, next_diff={result.next_difficulty_level}")
                return result
            except Exception as e:
                logger.error(f"Failed to validate LLM response: {e}")
                logger.warning("Falling back to heuristic evaluation")
        else:
            logger.warning("LLM returned unparseable response, falling back to heuristic evaluation")
    else:
        logger.warning("LLM call failed, using fallback evaluation")
    
    # Fallback evaluation if LLM fails
    logger.warning(f"Using fallback evaluation (LLM unavailable) - current_difficulty={current_difficulty}")
    
    # Enhanced heuristic evaluation based on multiple factors
    answer_lower = user_answer.lower().strip()
    answer_length = len(user_answer.strip())
    word_count = len(user_answer.split())
    
    # Analyze answer quality indicators
    has_technical_terms = any(word in answer_lower for word in [
        'algorithm', 'data', 'structure', 'complexity', 'optimize', 'implement',
        'function', 'class', 'method', 'variable', 'system', 'design', 'database',
        'api', 'backend', 'frontend', 'server', 'client', 'performance', 'scale'
    ])
    
    has_uncertainty = any(phrase in answer_lower for phrase in [
        "i don't know", "not sure", "i think maybe", "i guess", "um", "uh"
    ])
    
    has_structure = any(phrase in answer_lower for phrase in [
        'first', 'second', 'third', 'firstly', 'secondly', 'for example',
        'such as', 'because', 'therefore', 'however', 'additionally'
    ])
    
    # Scoring logic
    if answer_length < 30:
        # Very brief or no real answer
        technical = 2
        communication = 3
        confidence = 2
        overall = 2
        feedback = "Your answer was too brief. Please provide more detailed explanations with examples."
        next_diff = max(1, current_difficulty - 1)
    elif answer_length < 80 or has_uncertainty:
        # Short or uncertain answer
        technical = 4 + (1 if has_technical_terms else 0)
        communication = 4 + (1 if has_structure else 0)
        confidence = 3 if has_uncertainty else 5
        overall = 4
        feedback = "Try to elaborate more on your answer. Use specific examples and explain your reasoning clearly."
        next_diff = max(1, current_difficulty - 1)
    elif answer_length < 200:
        # Medium answer
        technical = 6 + (1 if has_technical_terms else 0)
        communication = 6 + (1 if has_structure else 0)
        confidence = 5 if has_uncertainty else 7
        overall = 6
        feedback = "Good effort! You're on the right track. Consider adding more depth to strengthen your response."
        next_diff = current_difficulty  # Stay at same level
    else:
        # Detailed answer
        technical = 7 + (1 if has_technical_terms else 0)
        communication = 7 + (1 if has_structure else 0)
        confidence = 6 if has_uncertainty else 8
        overall = 7 + (1 if has_technical_terms and has_structure else 0)
        feedback = "Excellent! You provided a comprehensive answer with good detail. Keep up the strong responses."
        next_diff = min(5, current_difficulty + 1)
    
    logger.info(f"Fallback scores: tech={technical}, comm={communication}, conf={confidence}, overall={overall}, next_diff={next_diff}")
    
    # Generate next question using the first question generator
    next_q = generate_first_question(mode, next_diff)
    
    return EvaluationResponse(
        technical_score=technical,
        communication_score=communication,
        confidence_score=confidence,
        overall_score=overall,
        feedback=feedback,
        next_difficulty_level=next_diff,
        next_question=next_q.question,
        category=next_q.category
    )
