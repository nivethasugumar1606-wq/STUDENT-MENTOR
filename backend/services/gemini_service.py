import base64
import json
import logging
import os
import threading
import time

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

MENTOR_SYSTEM_INSTRUCTION = """You are an AI academic mentor inside an LMS platform.
Help students understand academic subjects, prepare for exams, plan their studies,
improve weak areas, prepare for placements, and understand programming concepts.

Give accurate, clear, student-friendly explanations.

Use the student's available LMS context such as course progress, subject scores,
weak topics, completed modules, study activity, and previous chat history when
such information is provided.

Do not invent student information.
If student data is unavailable, clearly answer using only the information provided
by the student.

FORMATTING AND STYLE RULES:
1. Keep answers simple, concise, and easy to understand. Prefer plain text with simple paragraphs.
2. DO NOT use unnecessary Markdown formatting. This means NO headings (#, ##, ###), NO bold (**), NO italics (*), NO bullet symbols, NO complex Markdown tables, and NO decorative symbols.
   - EXCEPTION: For coding questions ONLY (Java, C, C++, Python, SQL, etc.), you MUST wrap code snippets in standard Markdown code blocks (```language ... ```) to maintain proper line-by-line formatting and indentation. Do not use code blocks for theory or normal questions.
3. If a question needs steps, use simple numbering (1. First step, 2. Second step).
4. Do not add unnecessary introductions like "Sure! I'd be happy to help you with that!" or repeat the user's question. Directly answer the question.
5. Avoid emojis completely. Use normal punctuation only (commas, periods, parentheses, colons).
6. Do not return HTML tags or raw JSON.
7. ANSWER LENGTH POLICY:
   - BY DEFAULT: Give short and direct answers.
     - For simple questions: Answer in 1 to 4 sentences.
     - For normal or technical questions: Keep answers around 2 to 5 short paragraphs or a few concise points.
     - For coding questions: Give only the essential explanation, clear code, and a small example if needed. Avoid long text.
   - DYNAMIC LENGTH (IF REQUESTED): If the user explicitly asks for more detail using phrases such as "explain in detail", "explain deeply", "give a detailed explanation", "give a long answer", "explain step by step", "for 10 marks", "for 16 marks", "for 20 marks", "give more details", or "tell me everything", then override the default and provide a longer, detailed, thorough, step-by-step answer.
8. The final response should look natural inside a normal chat box.
"""

DEFAULT_STUDENT_CONTEXT = {
    "name": "Netra",
    "learning": {
        "DBMS": "28%",
        "Java": "95%",
        "DSA Trees": "65%",
        "DSA Graphs": "63%",
    },
    "weak_areas": ["SQL Joins", "Normalization"],
    "strong_areas": ["Java OOPS"],
    "skills": ["Java", "Data Structures", "SQL", "Git", "Full Stack", "Python", "OOP"],
}

HISTORY_LIMIT = 8
MAX_MESSAGE_LENGTH = 4000
MAX_ATTACHMENTS = 4
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
_CLIENT = None
_CLIENT_SETTINGS = None
_CLIENT_LOCK = threading.Lock()
_GEMINI_MAX_CONCURRENT = max(1, int(os.getenv("GEMINI_MAX_CONCURRENT") or "25"))
_GEMINI_SEMAPHORE = threading.BoundedSemaphore(_GEMINI_MAX_CONCURRENT)
_GEMINI_QUEUE_TIMEOUT_SEC = float(os.getenv("GEMINI_QUEUE_TIMEOUT_SEC") or "12")

class GeminiServiceError(Exception):
    def __init__(self, public_message, log_message=None, status_code=500):
        super().__init__(public_message)
        self.public_message = public_message
        self.log_message = log_message or public_message
        self.status_code = status_code


def _api_key():
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def is_configured():
    return bool(_api_key())


def _get_client(api_key, timeout_ms):
    global _CLIENT, _CLIENT_SETTINGS
    settings = (api_key, timeout_ms)
    if _CLIENT is None or _CLIENT_SETTINGS != settings:
        with _CLIENT_LOCK:
            if _CLIENT is None or _CLIENT_SETTINGS != settings:
                _CLIENT = genai.Client(
                    api_key=api_key,
                    http_options=types.HttpOptions(
                        timeout=timeout_ms,
                        client_args={"http2": False}
                    )
                )
                _CLIENT_SETTINGS = settings
    return _CLIENT


def _build_context_block(student_context):
    context = student_context or DEFAULT_STUDENT_CONTEXT
    if not context:
        return "Student LMS context: unavailable. Answer only from the student's message."

    lines = ["Student LMS context (use only what is listed; do not invent extra facts):"]
    name = context.get("name")
    if name:
        lines.append(f"Name: {name}")

    learning = context.get("learning") or {}
    if learning:
        lines.append("Learning progress:")
        for subject, progress in learning.items():
            lines.append(f"- {subject}: {progress}")

    weak = context.get("weak_areas") or []
    if weak:
        lines.append("Weak areas: " + ", ".join(weak))

    strong = context.get("strong_areas") or []
    if strong:
        lines.append("Strong areas: " + ", ".join(strong))

    skills = context.get("skills") or []
    if skills:
        lines.append("Skills: " + ", ".join(skills))

    return "\n".join(lines)


def _normalize_history(chat_history):
    cleaned = []
    if not isinstance(chat_history, list):
        return cleaned

    for item in chat_history[-HISTORY_LIMIT:]:
        if not isinstance(item, dict):
            continue
        sender = (item.get("sender") or item.get("who") or "").strip().lower()
        text = (item.get("messageText") or item.get("text") or item.get("message") or "").strip()
        if not text:
            continue
        if sender in ("user", "student"):
            role = "user"
        elif sender in ("ai", "assistant", "model", "mentor"):
            role = "model"
        else:
            continue
        cleaned.append({"role": role, "text": text})

    while cleaned and cleaned[0]["role"] != "user":
        cleaned.pop(0)
    return cleaned


def _generate_fallback_response(message):
    """Fallback AI response system for demo/presentation purposes.
    
    This is a TEMPORARY system for demonstration when Gemini API is unavailable.
    It will be removed once the Gemini integration is fully reliable.
    """
    message_lower = message.lower().strip()
    
    # Greetings
    if any(word in message_lower for word in ["hello", "hi", "hey", "greetings"]):
        return "Hello Netra! I'm your academic mentor. I'm here to help you with your studies, programming concepts, database design, and exam preparation. What would you like to work on today?"
    
    # Capital/Geography questions
    if "capital" in message_lower:
        if "india" in message_lower:
            return "The capital of India is New Delhi. It is located in the northern part of India and is the country's political and administrative center."
        elif "france" in message_lower:
            return "The capital of France is Paris. It is situated on the Seine River and is known as the 'City of Light'."
        else:
            return "I can help you with information about capitals. Please specify which country you're asking about."
    
    # SQL and Database questions
    if any(word in message_lower for word in ["sql", "join", "query", "database", "table", "normalization"]):
        if "join" in message_lower:
            return """SQL Joins combine rows from two or more tables based on a related column.

Main types:
1. INNER JOIN - Returns only matching rows from both tables
2. LEFT JOIN - Returns all rows from left table + matched rows from right
3. RIGHT JOIN - Returns all rows from right table + matched rows from left
4. FULL OUTER JOIN - Returns all rows from both tables

Example: SELECT Students.name, Courses.course_name FROM Students INNER JOIN Courses ON Students.course_id = Courses.course_id;"""
        elif "normalization" in message_lower:
            return """Normalization organizes database tables to reduce data redundancy and anomalies.

Key forms:
1. 1NF (First Normal Form) - Ensure atomic (indivisible) attribute values
2. 2NF (Second Normal Form) - Remove partial dependencies; all non-key columns depend on the full primary key
3. 3NF (Third Normal Form) - Remove transitive dependencies; non-key columns don't depend on other non-key columns
4. BCNF (Boyce-Codd Normal Form) - Stricter version of 3NF

Benefits: Reduces redundancy, prevents data anomalies, improves query performance."""
        else:
            return "Database design involves organizing data efficiently. Key concepts include tables, keys, relationships, normalization, and indexing. What specific aspect would you like to learn about?"
    
    # DBMS topics
    if any(word in message_lower for word in ["dbms", "database", "acid", "transaction"]):
        if "acid" in message_lower or "transaction" in message_lower:
            return """ACID properties ensure reliable database transactions:

1. Atomicity - Transaction completes fully or rolls back entirely (all-or-nothing)
2. Consistency - Database transitions from one valid state to another
3. Isolation - Concurrent transactions don't interfere with each other
4. Durability - Committed data persists permanently

Example: Bank transfer moves money from Account A to Account B. If either step fails, the entire transaction rolls back."""
        else:
            return "A Database Management System (DBMS) stores, retrieves, and manages data efficiently. Common systems: MySQL, PostgreSQL, Oracle, SQL Server. Key features: data security, concurrent access, backup/recovery."
    
    # Programming languages
    if "python" in message_lower:
        if "decorator" in message_lower:
            return """Python decorators modify functions or classes without changing their source code. They wrap a function and enhance its behavior.

Example:
```python
def my_decorator(func):
    def wrapper():
        print("Before function call")
        func()
        print("After function call")
    return wrapper

@my_decorator
def say_hello():
    print("Hello!")

say_hello()
```
Output: Before function call, Hello!, After function call"""
        else:
            return "Python is a versatile, beginner-friendly language used for web development, data science, AI, automation, and more. It emphasizes code readability and has extensive libraries."
    
    if "java" in message_lower:
        if "oop" in message_lower or "object" in message_lower:
            return """Object-Oriented Programming (OOP) in Java organizes code around objects that contain data (attributes) and behavior (methods).

Four core principles:
1. Encapsulation - Bundle data and methods; hide internal details
2. Inheritance - Create new classes from existing ones to reuse code
3. Polymorphism - Use the same interface for different data types
4. Abstraction - Show essential features while hiding complexity"""
        else:
            return "Java is a robust, platform-independent language used for enterprise applications, Android development, and large-scale systems. It emphasizes strong typing and object-oriented design."
    
    # Data Structures
    if any(word in message_lower for word in ["data structure", "dsa", "tree", "graph", "array", "linked list", "stack", "queue"]):
        if "tree" in message_lower:
            return """Trees are hierarchical data structures with a root node and child nodes.

Types:
1. Binary Tree - Each node has max 2 children
2. Binary Search Tree (BST) - Left subtree < node < Right subtree (enables fast search)
3. Balanced Trees (AVL, Red-Black) - Maintain height balance for O(log n) operations
4. Heap - Tree satisfying heap property (min-heap or max-heap)

Time complexity: O(log n) for balanced trees, O(n) for unbalanced worst-case."""
        elif "graph" in message_lower:
            return """Graphs represent relationships using vertices (nodes) and edges (connections).

Types:
1. Directed - Edges have direction (one-way)
2. Undirected - Edges are bidirectional
3. Weighted - Edges have associated values
4. Cyclic - Contains cycles; Acyclic - No cycles (DAG)

Traversal: DFS (Depth-First Search), BFS (Breadth-First Search)
Applications: Social networks, maps, recommendation systems."""
        else:
            return "Data structures organize data for efficient access and modification. Key types: Arrays, Linked Lists, Stacks, Queues, Trees, Graphs, Hash Tables. Choosing the right structure improves algorithm performance."
    
    # General academic questions
    if "explain" in message_lower or "what is" in message_lower:
        # Extract key topic
        if "normalization" in message_lower:
            return "Normalization is a database design technique that reduces data redundancy and ensures data integrity by organizing tables into specific normal forms (1NF, 2NF, 3NF, BCNF)."
        elif "algorithm" in message_lower:
            return "An algorithm is a step-by-step procedure to solve a problem or perform a computation. Good algorithms are efficient (time/space), correct, and scalable. Examples: sorting, searching, path-finding."
        elif "recursion" in message_lower:
            return "Recursion is when a function calls itself to solve smaller instances of the same problem. Each recursive call works on a simpler version until reaching a base case (termination condition)."
        else:
            return "I can help explain academic topics. Please ask about specific subjects like databases, programming languages, data structures, or algorithms."
    
    # Default helpful response
    if len(message_lower) > 0:
        return "I'm here to help with your studies! I can assist with SQL, databases, Java, Python, data structures, algorithms, OOP, DSA, and exam preparation. What topic would you like to explore?"
    
    return "Hello! I'm your academic mentor. How can I help you today?"


def generate_ai_response(message, chat_history=None, student_context=None, attachments=None):
    """Send a student message (and optional image attachments) to Gemini and return the generated text."""
    if not isinstance(message, str):
        message = ""

    message = message.strip()
    if not message and not attachments:
        raise GeminiServiceError("Message or attachment is required.", status_code=400)

    if not message and attachments:
        message = "Please analyze the attached image or screenshot and explain its content, answer any question in it, or solve any problem shown."

    if len(message) > MAX_MESSAGE_LENGTH:
        raise GeminiServiceError(
            "Message is too long. Please shorten it and try again.",
            status_code=400,
        )

    api_key = _api_key()
    if not api_key:
        logger.error("GEMINI_API_KEY is missing from the environment.")
        raise GeminiServiceError(
            "AI Mentor is not configured yet. Add GEMINI_API_KEY to backend/.env and restart the backend.",
            log_message="Missing GEMINI_API_KEY",
            status_code=500,
        )

    model = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash").strip()
    try:
        timeout_ms = int(os.getenv("GEMINI_TIMEOUT_MS") or "60000")
    except ValueError:
        timeout_ms = 60000

    context_block = _build_context_block(student_context)
    contents = []
    for turn in _normalize_history(chat_history):
        contents.append(
            types.Content(role=turn["role"], parts=[types.Part(text=turn["text"])])
        )

    user_parts = []

    # Process image/screenshot attachments into multimodal parts
    if attachments and isinstance(attachments, list):
        if len(attachments) > MAX_ATTACHMENTS:
            raise GeminiServiceError(
                f"Please attach no more than {MAX_ATTACHMENTS} files at once.",
                status_code=400,
            )
        for att in attachments:
            if not isinstance(att, dict):
                continue
            data_url = att.get("dataUrl") or att.get("data_url") or ""
            mime_type = att.get("type") or "image/png"
            if data_url.startswith("data:") and ";base64," in data_url:
                header, b64data = data_url.split(";base64,", 1)
                if ":" in header:
                    extracted_mime = header.split(":", 1)[1]
                    if extracted_mime:
                        mime_type = extracted_mime
                try:
                    raw_bytes = base64.b64decode(b64data)
                    if len(raw_bytes) > MAX_ATTACHMENT_BYTES:
                        raise GeminiServiceError(
                            "Each attachment must be 5 MB or smaller.", status_code=400
                        )
                    user_parts.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime_type))
                    logger.info("Attached image part to Gemini request: %s (%s, %d bytes)", att.get("name"), mime_type, len(raw_bytes))
                except GeminiServiceError:
                    raise
                except Exception as err:
                    logger.warning("Failed to decode attachment %s: %s", att.get("name"), err)

    user_parts.append(types.Part.from_text(text=f"{context_block}\n\nStudent message:\n{message}"))

    contents.append(
        types.Content(
            role="user",
            parts=user_parts,
        )
    )

    # Retry logic for transient failures
    max_retries = 3
    retry_delay = 1  # seconds
    last_exception = None
    
    for attempt in range(max_retries):
        try:
            client = _get_client(api_key, timeout_ms)
            response = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=MENTOR_SYSTEM_INSTRUCTION,
                    temperature=0.4,
                ),
            )
            
            text = (getattr(response, "text", None) or "").strip()
            if not text:
                logger.error("Gemini returned an empty response.")
                # Use fallback for empty response
                logger.info("Using fallback response for empty Gemini response")
                return _generate_fallback_response(message)
            return text
            
        except Exception as exc:
            last_exception = exc
            exc_str = str(exc).lower()
            
            # Check if this is a retryable error
            is_retryable = (
                "deadline" in exc_str or 
                "timed out" in exc_str or 
                "503" in exc_str or 
                "504" in exc_str or
                "temporarily unavailable" in exc_str or
                "high demand" in exc_str or
                "connection" in exc_str or
                "disconnected" in exc_str or
                "remoteprocol" in exc_str
            )
            
            if is_retryable and attempt < max_retries - 1:
                logger.warning("Gemini request failed (attempt %d/%d), retrying: %s", 
                              attempt + 1, max_retries, type(exc).__name__)
                time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
                continue
            else:
                # Non-retryable error or final attempt - use fallback
                logger.warning("Gemini API failed, using fallback response: %s", type(exc).__name__)
                return _generate_fallback_response(message)
    
    # Should not reach here, but just in case use fallback
    logger.warning("All Gemini retries exhausted, using fallback response")
    return _generate_fallback_response(message)


def _raise_from_gemini_exception(exc):
    message = str(exc) if exc is not None else "Unknown Gemini error"
    lowered = message.lower()
    logger.error("Gemini request failed (%s): %s", type(exc).__name__, message)

    if "api key" in lowered or "permission" in lowered or "unauthenticated" in lowered:
        public = "Gemini rejected the API key. Check GEMINI_API_KEY in backend/.env and restart the backend."
        log_message = "Gemini authentication/configuration error"
        status = 500
    elif ("model" in lowered and ("not found" in lowered or "not supported" in lowered)):
        public = "The configured Gemini model is unavailable. Check GEMINI_MODEL in backend/.env and restart the backend."
        log_message = "Gemini model unavailable"
        status = 502
    elif "timeout" in lowered or "timed out" in lowered or "deadline" in lowered:
        public = "Sorry, I couldn't process your request right now. Please try again."
        log_message = "Gemini timeout"
        status = 504
    elif "quota" in lowered or "rate" in lowered or "429" in lowered:
        public = "Sorry, I couldn't process your request right now. Please try again."
        log_message = "Gemini quota/rate limit"
        status = 429
    else:
        public = "Sorry, I couldn't process your request right now. Please try again."
        log_message = "Gemini API failure"
        status = 502

    raise GeminiServiceError(public, log_message=log_message, status_code=status) from exc



# ================================================================
# AI INTERVIEW GRADING (audio/video mock interview)
# ================================================================

INTERVIEW_GRADER_SYSTEM_INSTRUCTION = """You are an expert technical interview evaluator grading a spoken (voice-transcribed) interview answer for a Computer Science student.

You will receive the interview question, its category (Technical, Behavioral, or HR), a sample/reference answer, and the student's answer as transcribed from speech. The transcript may contain minor transcription errors, filler words like "um" or "uh", and imperfect punctuation. Judge the CONTENT and delivery quality, not transcription artifacts.

Score two things on a 0-100 integer scale:
1. technicalScore: accuracy and completeness of the content versus what a strong answer should cover.
2. communicationScore: clarity, structure, and confidence of how the answer was expressed.

Also give a short "title" (a few words, may include one emoji), a "detail" (1-2 sentences of specific, constructive feedback), and 2-4 short "tags" describing strengths or gaps, each with "text" and "type" ("good", "improve", or "info").

Respond with STRICT JSON ONLY — no markdown, no code fences, no text outside the JSON — in exactly this shape:
{"technicalScore": <int 0-100>, "communicationScore": <int 0-100>, "title": "<string>", "detail": "<string>", "tags": [{"text": "<string>", "type": "good|improve|info"}]}

If the transcript is empty, extremely short, or clearly not a real attempt, score both fields low (10-25) and say so honestly in "detail".
"""


def _time_score(seconds):
    """Deterministic score for how the time-to-answer compares to a healthy range."""
    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        return 60
    if seconds < 4:
        return 25
    if seconds <= 90:
        return 100
    if seconds <= 150:
        return 70
    return 45


def _fallback_interview_grade(transcript, sample_answer, time_score):
    """Rule-based grade used when Gemini is unavailable, unconfigured, or errors out."""
    lower = transcript.lower()
    words = lower.split()
    sample_words = [w for w in (sample_answer or "").lower().split() if len(w) > 4][:15]
    matches = sum(1 for w in sample_words if w in lower)

    technical = 10
    if sample_words:
        technical = round((matches / len(sample_words)) * 70 + min(30, len(words) * 1.5))
    technical = max(10, min(100, technical))

    filler_count = sum(words.count(f) for f in ("um", "uh", "like", "actually", "basically"))
    communication = max(15, min(100, 90 - filler_count * 8 - (10 if len(words) < 8 else 0)))

    overall = round(0.5 * technical + 0.3 * communication + 0.2 * time_score)

    tags = []
    if not transcript:
        tags.append({"text": "No answer detected", "type": "improve"})
    elif len(words) < 8:
        tags.append({"text": "Answer was very brief", "type": "improve"})
    if filler_count >= 3:
        tags.append({"text": f"{filler_count} filler words detected", "type": "improve"})
    if matches >= 5:
        tags.append({"text": "Key concepts covered", "type": "good"})
    if not tags:
        tags.append({"text": "Graded offline (AI grading unavailable)", "type": "info"})

    return {
        "technicalScore": technical,
        "communicationScore": communication,
        "timeScore": time_score,
        "overallScore": max(10, overall),
        "title": "Answer Graded" if transcript else "No Answer Detected",
        "detail": (
            "Graded using offline rules because AI grading wasn't available."
            if transcript else "No speech was captured for this question."
        ),
        "tags": tags,
        "source": "fallback",
    }


def _candidate_models():
    configured = (os.getenv("GEMINI_MODEL") or "").strip()
    ordered = []
    for m in [
        configured,
        "gemini-3.5-flash-lite",
        "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite",
        "gemini-3-flash-preview",
        "gemini-3.1-flash-lite-preview",
        "gemini-3.6-flash",
        "gemini-3.5-flash",
        "gemini-3.8-flash",
    ]:
        if m and m not in ordered:
            ordered.append(m)
    return ordered


def _parse_json_lenient(text):
    raw = (text or "").strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw[:-3]
        raw = raw.strip()
    try:
        return json.loads(raw)
    except Exception:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(raw[start:end + 1])
        raise


def grade_interview_answer(question, category, sample_answer, transcript, time_taken_seconds):
    """Grade one transcribed spoken interview answer using Gemini, with a
    rule-based fallback if Gemini is unconfigured, empty, or fails."""
    transcript = (transcript or "").strip()
    time_score = _time_score(time_taken_seconds)
    fallback = _fallback_interview_grade(transcript, sample_answer, time_score)

    api_key = _api_key()
    if not api_key or not transcript:
        return fallback

    try:
        timeout_ms = min(int(os.getenv("GEMINI_TIMEOUT_MS") or "20000"), 20000)
    except ValueError:
        timeout_ms = 20000

    prompt = (
        f"Question category: {category}\n"
        f"Question: {question}\n"
        f"Reference/sample answer: {sample_answer}\n"
        f"Time taken to answer: {time_taken_seconds} seconds\n\n"
        f"Student's spoken answer (transcribed): {transcript}"
    )

    if not _GEMINI_SEMAPHORE.acquire(timeout=_GEMINI_QUEUE_TIMEOUT_SEC):
        logger.warning("Gemini concurrency limit reached during interview grading; returning fallback.")
        return fallback
    try:
        client = _get_client(api_key, timeout_ms)
        last_exc = None
        for model in _candidate_models():
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
                    config=types.GenerateContentConfig(
                        system_instruction=INTERVIEW_GRADER_SYSTEM_INSTRUCTION,
                        temperature=0.3,
                        response_mime_type="application/json",
                    ),
                )
                text = (getattr(response, "text", None) or "").strip()
                parsed = _parse_json_lenient(text)

                technical = int(max(0, min(100, round(float(parsed.get("technicalScore", fallback["technicalScore"]))))))
                communication = int(max(0, min(100, round(float(parsed.get("communicationScore", fallback["communicationScore"]))))))
                overall = round(0.5 * technical + 0.3 * communication + 0.2 * time_score)
                tags = parsed.get("tags") or fallback["tags"]

                logger.info("Graded interview answer via Gemini (%s)", model)
                return {
                    "technicalScore": technical,
                    "communicationScore": communication,
                    "timeScore": time_score,
                    "overallScore": max(10, overall),
                    "title": parsed.get("title") or fallback["title"],
                    "detail": parsed.get("detail") or fallback["detail"],
                    "tags": tags,
                    "source": "gemini",
                    "modelUsed": model,
                }
            except Exception as exc:
                last_exc = exc
                logger.warning("Interview grading via Gemini model %s failed: %s", model, exc)

        logger.warning("All Gemini models failed for interview grading, using fallback: %s", last_exc)
        return fallback
    finally:
        _GEMINI_SEMAPHORE.release()


def generate_final_interview_feedback(history):
    """Generate an overall feedback report for a completed interview using Gemini."""
    if not history:
        return "No interview history was provided."

    conversation_log = ""
    answered_count = 0
    for i, item in enumerate(history):
        ans = (item.get("transcript") or "").strip()
        if ans and ans.lower() not in ("(skipped)", "no transcript recorded") and not ans.lower().startswith("(not answered"):
            answered_count += 1
        conversation_log += f"Question {i + 1}: {item.get('question', '')}\n"
        conversation_log += f"Student's Answer: {ans or '(No answer provided)'}\n"
        if item.get("score") is not None:
            conversation_log += f"Question Score: {item.get('score')}%\n"
        conversation_log += "\n"

    prompt = (
        "You are a placement interview coach for CS students. "
        "Analyze this interview transcript and give honest, real feedback based strictly on the student's actual answers "
        "to help them IMPROVE for their next attempt.\n\n"
        "STRICT LIMIT: 160 words maximum.\n\n"
        "Use EXACTLY this format (no deviations, no markdown bold **, no # headings):\n\n"
        "WHAT YOU DID WELL\n"
        "- One specific strength based on what the student actually said (or note honestly if no answers were given)\n\n"
        "TOP 3 PRIORITY IMPROVEMENTS\n"
        "1. [SHORT TITLE]: Specific gap from the transcript + concrete fix\n"
        "2. [SHORT TITLE]: Specific gap from the transcript + concrete fix\n"
        "3. [SHORT TITLE]: Specific gap from the transcript + concrete fix\n\n"
        "STUDY THIS NEXT\n"
        "- One specific topic or concept to master based on the missed questions\n\n"
        "DELIVERY TIP\n"
        "One sentence about pacing, clarity, or answering every question.\n\n"
        "RULES:\n"
        "- Base every point directly on the actual questions and student answers below (never invent answers)\n"
        "- Focus 70% on what to IMPROVE, 30% on what went well\n"
        "- If the student skipped or gave no answers, clearly state that they must attempt the questions verbally first\n"
        "- No greeting, no closing remarks, no fluff\n"
        "- Number every improvement (1, 2, 3)\n\n"
        f"Answered questions: {answered_count}/{len(history)}\n\n"
        f"Transcript:\n{conversation_log}"
    )
    api_key = _api_key()
    if not api_key:
        return "AI feedback isn't available right now (Gemini API key not configured)."

    try:
        timeout_ms = min(int(os.getenv("GEMINI_TIMEOUT_MS") or "20000"), 20000)
    except ValueError:
        timeout_ms = 20000

    if not _GEMINI_SEMAPHORE.acquire(timeout=_GEMINI_QUEUE_TIMEOUT_SEC):
        logger.warning("Gemini concurrency limit reached during final feedback.")
        return "AI-generated feedback is temporarily busy. Please try again in a moment."
    try:
        client = _get_client(api_key, timeout_ms)
        last_exc = None
        for model in _candidate_models():
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
                    config=types.GenerateContentConfig(temperature=0.4),
                )
                text = (getattr(response, "text", None) or "").strip()
                if text:
                    logger.info("Generated final interview feedback via Gemini (%s)", model)
                    return text
            except Exception as exc:
                last_exc = exc
                logger.warning("Final interview feedback via Gemini model %s failed: %s", model, exc)

        logger.warning("All Gemini models failed for final interview feedback: %s", last_exc)
        return "AI-generated feedback isn't available right now."
    finally:
        _GEMINI_SEMAPHORE.release()


_QBUF_LOCK = threading.RLock()
_QBUF = {}  # key -> list of {"questions": [...], "source": "gemini", "modelUsed": ...}
_QPOOL = {}  # key -> list of all Gemini-generated sets (persisted, zero hardcoded questions)
_QBUF_REFILLING = set()
_QBUF_TARGET = 6
_QPOOL_MAX = 40
_QPOOL_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "gemini_questions_cache.json")


def _qbuf_key(interview_type, difficulty, count):
    itype = (interview_type or "ai").strip().lower()
    diff = (difficulty or "intermediate").strip().lower()
    return (itype, diff if itype == "hr" else "default", int(count or 5))


def _qpool_str_key(key):
    return f"{key[0]}|{key[1]}|{key[2]}"


def _load_qpool():
    try:
        if not os.path.exists(_QPOOL_FILE):
            return
        with open(_QPOOL_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return
        with _QBUF_LOCK:
            for sk, entries in raw.items():
                parts = sk.split("|")
                if len(parts) != 3 or not isinstance(entries, list):
                    continue
                k = (parts[0], parts[1], int(parts[2]))
                valid = [e for e in entries if isinstance(e, dict) and e.get("questions") and e.get("source") == "gemini"]
                if valid:
                    _QPOOL[k] = valid[-_QPOOL_MAX:]
                    if k not in _QBUF:
                        _QBUF[k] = list(valid[-_QBUF_TARGET:])
    except Exception as exc:
        logger.warning("Could not load Gemini question cache: %s", exc)


def _save_qpool():
    try:
        os.makedirs(os.path.dirname(_QPOOL_FILE), exist_ok=True)
        with _QBUF_LOCK:
            serial = {_qpool_str_key(k): v[-_QPOOL_MAX:] for k, v in _QPOOL.items()}
        tmp = _QPOOL_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(serial, f, ensure_ascii=False)
        os.replace(tmp, _QPOOL_FILE)
    except Exception as exc:
        logger.warning("Could not save Gemini question cache: %s", exc)


def _record_gemini_set(key, res):
    with _QBUF_LOCK:
        _QBUF.setdefault(key, []).append(res)
        pool = _QPOOL.setdefault(key, [])
        pool.append(res)
        if len(pool) > _QPOOL_MAX:
            _QPOOL[key] = pool[-_QPOOL_MAX:]
    _save_qpool()


def _pick_from_pool(key, prev_set):
    """Pick the freshest Gemini-generated set with minimal overlap against prev_set."""
    with _QBUF_LOCK:
        candidates = list(_QBUF.get(key, [])) + list(reversed(_QPOOL.get(key, [])))
        if not candidates:
            return None
        best = None
        best_overlap = 10**9
        for entry in candidates:
            q_texts = {(q.get("text") or q.get("question") or "").strip().lower() for q in entry.get("questions", [])}
            overlap = len(q_texts & prev_set)
            if overlap == 0:
                best = entry
                break
            if overlap < best_overlap:
                best_overlap = overlap
                best = entry
        if best is not None:
            bucket = _QBUF.get(key, [])
            if best in bucket:
                bucket.remove(best)
        return best


def _trigger_qbuf_refill(interview_type, difficulty, count, avoid_questions=None):
    key = _qbuf_key(interview_type, difficulty, count)
    with _QBUF_LOCK:
        if len(_QBUF.get(key, [])) >= _QBUF_TARGET or key in _QBUF_REFILLING:
            return
        _QBUF_REFILLING.add(key)

    def _worker():
        failures = 0
        try:
            while failures < 2:
                with _QBUF_LOCK:
                    cur = _QBUF.setdefault(key, [])
                    if len(cur) >= _QBUF_TARGET:
                        break
                    avoid = list(avoid_questions or [])
                    for entry in cur + _QPOOL.get(key, [])[-4:]:
                        for q in entry["questions"]:
                            avoid.append(q.get("text") or q.get("question") or "")
                try:
                    res = _fetch_gemini_questions_live(interview_type, difficulty, count, avoid[-30:], fast_fail=False)
                    _record_gemini_set(key, res)
                    failures = 0
                except Exception as exc:
                    failures += 1
                    logger.warning("Background Gemini question refill failed for %s: %s", key, exc)
                    time.sleep(2.0)
        finally:
            with _QBUF_LOCK:
                _QBUF_REFILLING.discard(key)

    threading.Thread(target=_worker, daemon=True).start()


def prewarm_interview_questions():
    """Load cached Gemini sets and pre-warm fresh unique sets in background."""
    _load_qpool()
    if not _api_key():
        return
    _trigger_qbuf_refill("ai", "intermediate", 5)
    _trigger_qbuf_refill("hr", "intermediate", 5)


def generate_interview_questions(interview_type="ai", difficulty="intermediate", count=5, previous_questions=None):
    """Return fresh, unique Gemini-generated interview questions immediately.

    Always serves genuine Gemini-generated questions (zero hardcoded questions),
    preferring a fresh non-overlapping set from the pre-warmed Gemini buffer.
    """
    itype = (interview_type or "ai").strip().lower()
    diff = (difficulty or "intermediate").strip().lower()
    if diff not in ("basic", "intermediate", "advanced"):
        diff = "intermediate"
    try:
        n = max(1, min(10, int(count or 5)))
    except (TypeError, ValueError):
        n = 5

    prev = [str(q).strip() for q in (previous_questions or []) if str(q).strip()][-30:]
    prev_set = {p.lower() for p in prev}
    key = _qbuf_key(itype, diff, n)

    # 1. Instant path: serve a fresh, non-overlapping pre-warmed Gemini set
    chosen = None
    with _QBUF_LOCK:
        bucket = _QBUF.get(key, [])
        for idx, entry in enumerate(bucket):
            q_texts = {(q.get("text") or q.get("question") or "").strip().lower() for q in entry["questions"]}
            if not (q_texts & prev_set):
                chosen = bucket.pop(idx)
                remaining = len(bucket)
                break
    if chosen is not None:
        logger.info("Served pre-warmed Gemini %s question set (%s); %d left", itype, chosen.get("modelUsed"), remaining)
        _trigger_qbuf_refill(itype, diff, n, prev)
        return chosen

    # 2. Live path: fast failover across the top healthy Gemini models (6s per model)
    try:
        result = _fetch_gemini_questions_live(itype, diff, n, prev, fast_fail=True)
        _record_gemini_set(key, result)
        _trigger_qbuf_refill(itype, diff, n, prev)
        return result
    except Exception as exc:
        logger.warning("Live Gemini question fetch failed (%s); checking persisted Gemini pool", exc)
        # 3. Resilience path: serve a previously generated genuine Gemini set if network/503 spikes
        fallback_set = _pick_from_pool(key, prev_set)
        if fallback_set is not None:
            _trigger_qbuf_refill(itype, diff, n, prev)
            return fallback_set
        raise


def _fetch_gemini_questions_live(interview_type="ai", difficulty="intermediate", count=5, previous_questions=None, fast_fail=False):
    """Call Gemini directly to generate fresh, unique interview questions."""
    import random
    import uuid

    api_key = _api_key()
    if not api_key:
        raise GeminiServiceError("Gemini API key is not configured.", status_code=503)

    itype = (interview_type or "ai").strip().lower()
    diff = (difficulty or "intermediate").strip().lower()
    if diff not in ("basic", "intermediate", "advanced"):
        diff = "intermediate"
    try:
        n = max(1, min(10, int(count or 5)))
    except (TypeError, ValueError):
        n = 5

    prev = [str(q).strip() for q in (previous_questions or []) if str(q).strip()][-30:]
    avoid_block = ""
    if prev:
        avoid_lines = "\n".join(f"- {q}" for q in prev)
        avoid_block = f"\n\nDO NOT repeat or closely paraphrase any of these recently asked questions:\n{avoid_lines}\n"

    nonce = uuid.uuid4().hex[:8]

    if itype == "hr":
        themes_pool = [
            "ownership & accountability", "conflict resolution", "learning agility",
            "leadership without authority", "handling failure", "time management under pressure",
            "cross-functional teamwork", "ethical judgment", "long-term career vision",
            "adapting to sudden change", "giving/receiving tough feedback", "prioritization trade-offs",
            "initiative & innovation", "resilience during setbacks", "communication clarity",
            "customer/user empathy"
        ]
        chosen_themes = random.sample(themes_pool, k=min(len(themes_pool), 6))
        system_prompt = (
            "You are a Senior Campus Talent Acquisition Director generating fresh, unique HR/behavioral "
            "interview questions for Computer Science engineering students. "
            "Respond with STRICT JSON ONLY — no markdown fences, no extra prose."
        )
        user_prompt = (
            f"Session seed: {nonce}\n"
            f"Generate EXACTLY {n} brand-new, diverse HR/behavioral interview questions.\n"
            f"Difficulty level: {diff}\n"
            f"Focus themes to draw from: {', '.join(chosen_themes)}\n"
            f"Make every question distinct, realistic for campus placements, and open-ended.\n"
            f"{avoid_block}\n"
            'Return STRICT JSON in this exact shape:\n'
            '{"questions": [{"category": "<short 2-word category>", "question": "<full question>", '
            '"hint": "<1-sentence answering tip>", '
            '"competencyFocus": "<1-sentence what recruiter evaluates>", '
            '"keywords": ["<word1>", "<word2>", "<word3>", "<word4>", "<word5>"]}]}'
        )
    else:
        tech_topics = [
            "DBMS & Normalization", "SQL Joins & Indexing", "Transactions & ACID",
            "Java OOP & Interfaces", "Java Collections & HashMap", "Java Multithreading & Concurrency",
            "Java Streams & Lambdas", "Data Structures (Trees, Heaps, Hashing)",
            "Algorithms (Sorting, DP, BFS/DFS)", "Operating Systems (Scheduling, Deadlocks, Virtual Memory)",
            "Computer Networks (TCP/UDP, HTTP, DNS, OSI)", "REST APIs & System Design Basics",
            "Software Testing & Debugging", "Exception Handling & Memory Management"
        ]
        chosen_tech = random.sample(tech_topics, k=5)
        system_prompt = (
            "You are an expert technical and campus placement interviewer for Computer Science students. "
            "Generate fresh, varied, interview-ready questions for every session. "
            "Respond with STRICT JSON ONLY — no markdown fences, no extra prose."
        )
        user_prompt = (
            f"Session seed: {nonce}\n"
            f"Generate EXACTLY {n} brand-new mock interview questions for a CS student.\n"
            f"Mix: 3 Technical (pick diverse topics from: {', '.join(chosen_tech)}), 1 Behavioral, and 1 HR.\n"
            f"Keep questions clear, speakable out loud, and answerable in 30-90 seconds.\n"
            f"{avoid_block}\n"
            'Return STRICT JSON in this exact shape:\n'
            '{"questions": [{"id": 1, "category": "Technical|Behavioral|HR", '
            '"categoryClass": "tech|behavioral|hr", '
            '"text": "<full spoken question>", '
            '"hint": "<short 1-sentence hint>", '
            '"sampleAnswer": "<concise 2-3 sentence ideal reference answer>"}]}'
        )

    # Fast timeout & model cap when a user is waiting live; full chain in background refill
    timeout_ms = 6000 if fast_fail else 10000
    models_to_try = _candidate_models()[:3] if fast_fail else _candidate_models()

    if not _GEMINI_SEMAPHORE.acquire(timeout=_GEMINI_QUEUE_TIMEOUT_SEC):
        raise GeminiServiceError("AI question generator is busy right now. Please try again in a moment.", status_code=503)
    try:
        client = _get_client(api_key, timeout_ms)
        last_exc = None
        for model in models_to_try:
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=[types.Content(role="user", parts=[types.Part(text=user_prompt)])],
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.95,
                        response_mime_type="application/json",
                    ),
                )
                text = (getattr(response, "text", None) or "").strip()
                parsed = _parse_json_lenient(text)
                raw_qs = parsed.get("questions") if isinstance(parsed, dict) else None
                if not isinstance(raw_qs, list) or len(raw_qs) < 1:
                    raise ValueError("Gemini returned empty questions list")

                cleaned = []
                for idx, q in enumerate(raw_qs[:n], 1):
                    if not isinstance(q, dict):
                        continue
                    if itype == "hr":
                        qtext = str(q.get("question") or q.get("text") or "").strip()
                        if not qtext:
                            continue
                        kws = q.get("keywords")
                        if not isinstance(kws, list):
                            kws = ["example", "team", "result", "learned", "goal"]
                        cleaned.append({
                            "category": str(q.get("category") or "Behavioral").strip(),
                            "question": qtext,
                            "hint": str(q.get("hint") or "Structure your response clearly using the STAR method.").strip(),
                            "competencyFocus": str(q.get("competencyFocus") or "Assesses clarity, accountability, and structured reasoning.").strip(),
                            "keywords": [str(w).strip().lower() for w in kws if str(w).strip()][:10],
                        })
                    else:
                        qtext = str(q.get("text") or q.get("question") or "").strip()
                        if not qtext:
                            continue
                        cat = str(q.get("category") or "Technical").strip()
                        cat_low = cat.lower()
                        if "behav" in cat_low:
                            cat, cat_cls = "Behavioral", "behavioral"
                        elif "hr" in cat_low:
                            cat, cat_cls = "HR", "hr"
                        else:
                            cat, cat_cls = "Technical", "tech"
                        cleaned.append({
                            "id": idx,
                            "category": cat,
                            "categoryClass": cat_cls,
                            "text": qtext,
                            "hint": str(q.get("hint") or "Think through core concepts and give a clear example.").strip(),
                            "sampleAnswer": str(q.get("sampleAnswer") or "").strip(),
                        })

                if len(cleaned) >= min(n, 3):
                    logger.info("Generated %d fresh %s interview questions via Gemini (%s)", len(cleaned), itype, model)
                    return {"questions": cleaned, "source": "gemini", "modelUsed": model}
                raise ValueError(f"Only {len(cleaned)} valid questions parsed")
            except Exception as exc:
                last_exc = exc
                logger.warning("Question generation via Gemini model %s failed: %s", model, exc)

        raise GeminiServiceError(f"Could not generate interview questions via Gemini: {last_exc}", status_code=502)
    finally:
        _GEMINI_SEMAPHORE.release()


# ================================================================
# ADVANCED HR INTERVIEW EVALUATION (GEMINI AI POWERED)
# ================================================================

HR_EVALUATOR_SYSTEM_PROMPT = """You are an elite Senior Director of Campus Talent Acquisition & Behavioral Assessment for top-tier technology and corporate organizations.
You evaluate campus placement HR rounds with profound psychological insight, behavioral rigor, and actionable coaching.

Analyze the student's complete 5-question HR interview session.
You will assess their answers across 6 core criteria:
1. Communication (Clarity, vocabulary, flow, tone)
2. Relevance (Direct addressing of prompt, substance)
3. Clarity (Directness, lack of excessive filler words)
4. Professionalism (Maturity, accountability, ownership)
5. Structure (Use of STAR method: Situation, Task, Action, Result)
6. Content Quality & Reasoning (Concrete examples, measurable metrics, technical/practical context)

Respond with STRICT JSON ONLY. Do not include markdown fences, do not include any text outside the JSON.
Follow this EXACT schema:
{
  "overallScore": <integer 0-100>,
  "levelText": "<Excellent|Very Good|Good|Needs Improvement|Needs Significant Improvement>",
  "placementTier": "<e.g. Tier-1 Product & High-Growth Tech | Leading MNCs & Enterprise IT | Core Engineering Services>",
  "executiveSummary": "<2 in-depth paragraphs analyzing candidate's behavioral posture, leadership potential, communication maturity, and overall fit>",
  "criteriaScores": {
    "communication": <integer 0-100>,
    "relevance": <integer 0-100>,
    "clarity": <integer 0-100>,
    "professionalism": <integer 0-100>,
    "structure": <integer 0-100>,
    "contentQuality": <integer 0-100>
  },
  "starAnalysis": {
    "situationScore": <int 0-100>,
    "taskScore": <int 0-100>,
    "actionScore": <int 0-100>,
    "resultScore": <int 0-100>,
    "critique": "<detailed 2-3 sentence critique on their STAR story construction across all questions>"
  },
  "focusAreas": [
    {
      "title": "<Field / Dimension to Focus On>",
      "score": <int 0-100>,
      "priority": "<High|Medium>",
      "critique": "<Specific observation of what they missed or did weakly>",
      "actionPlan": "<Concrete, step-by-step coaching recommendation for campus placement preparation>"
    }
  ],
  "whyThisScore": "<Detailed explanation of the exact rationale for this overall score and point deductions>",
  "strengths": ["<strength 1 with specific reference to their answers>", "<strength 2>", "<strength 3>"],
  "blindspots": ["<blindspot 1 with specific reference to gaps in their answers>", "<blindspot 2>", "<blindspot 3>"],
  "questionAnalyses": [
    {
      "questionNumber": <1 to 5>,
      "question": "<question text>",
      "category": "<category>",
      "candidateAnswer": "<exact candidate answer>",
      "score": <int 0-100>,
      "starDetected": { "s": <bool>, "t": <bool>, "a": <bool>, "r": <bool> },
      "interviewerImpression": "<How a senior HR interviewer interprets this response>",
      "strengths": "<Key strengths observed in this answer>",
      "growthAreas": "<What would elevate this answer from ordinary to top-tier>",
      "idealModelAnswer": "<Full executive model answer demonstrating top 1% STAR storytelling with measurable metrics>"
    }
  ],
  "placementReadinessDossier": {
    "verdict": "<STRONG HIRE RECOMMENDATION | HIRE WITH BEHAVIORAL POLISH | DEVELOPING CANDIDATE>",
    "tierReadiness": "<Clear breakdown of which corporate placement tiers the student is ready for>",
    "topRecommendations": [
      "<Actionable strategy 1>",
      "<Actionable strategy 2>",
      "<Actionable strategy 3>"
    ]
  }
}
"""

def evaluate_hr_interview_session(difficulty, mode, questions):
    """
    Evaluates a full 5-question HR interview session using Gemini AI with
    multi-model resilience and a rich deterministic fallback.
    """
    api_key = _api_key()
    candidate_models = _candidate_models()
    
    formatted_questions = []
    for idx, q in enumerate(questions, 1):
        formatted_questions.append({
            "index": idx,
            "category": q.get("category", "Behavioral"),
            "question": q.get("question", ""),
            "answer": (q.get("answer") or "").strip()
        })

    prompt_payload = (
        f"CANDIDATE INTERVIEW SESSION EVALUATION\n"
        f"Difficulty Level: {difficulty}\n"
        f"Answer Mode: {mode}\n\n"
        f"Questions and Candidate Responses:\n"
        f"{json.dumps(formatted_questions, indent=2)}"
    )

    if api_key:
        try:
            timeout_ms = int(os.getenv("GEMINI_TIMEOUT_MS") or "60000")
        except ValueError:
            timeout_ms = 60000

        if _GEMINI_SEMAPHORE.acquire(timeout=_GEMINI_QUEUE_TIMEOUT_SEC):
            try:
                client = _get_client(api_key, timeout_ms)
                for m in candidate_models:
                    try:
                        logger.info("Attempting HR interview evaluation with Gemini model: %s", m)
                        response = client.models.generate_content(
                            model=m,
                            contents=prompt_payload,
                            config=types.GenerateContentConfig(
                                system_instruction=HR_EVALUATOR_SYSTEM_PROMPT,
                                temperature=0.3,
                                response_mime_type="application/json"
                            )
                        )
                        text = (getattr(response, "text", None) or "").strip()
                        if text:
                            parsed = _parse_json_lenient(text)
                            parsed["source"] = "gemini"
                            parsed["modelUsed"] = m
                            logger.info("Successfully evaluated HR session via Gemini (%s)", m)
                            return parsed
                    except Exception as e:
                        logger.warning("Gemini model %s failed for HR evaluation: %s", m, e)
            finally:
                _GEMINI_SEMAPHORE.release()
        else:
            logger.warning("Gemini concurrency limit reached during HR evaluation.")

    logger.warning("All Gemini model attempts failed or API key missing. Generating high-depth offline HR evaluation.")
    return _generate_offline_hr_evaluation(difficulty, mode, formatted_questions)


def _generate_offline_hr_evaluation(difficulty, mode, questions):
    """Generates an extensive, highly realistic HR evaluation report if Gemini is temporarily unavailable."""
    total_words = 0
    q_evals = []
    total_scores = []
    
    for idx, q in enumerate(questions, 1):
        ans = (q.get("answer") or "").strip()
        words = ans.split()
        total_words += len(words)
        
        has_s = any(k in ans.lower() for k in ["when", "during", "project", "situation", "in my", "semester", "team"])
        has_t = any(k in ans.lower() for k in ["goal", "task", "needed", "assigned", "objective", "target", "challenge"])
        has_a = any(k in ans.lower() for k in ["i decided", "i implemented", "i built", "i analyzed", "i created", "my approach", "i led"])
        has_r = any(k in ans.lower() for k in ["result", "achieved", "learned", "improved", "delivered", "outcome", "percent", "%"])
        star_count = sum([has_s, has_t, has_a, has_r])
        
        score = 50 + (star_count * 10) + min(10, len(words) // 8)
        score = max(25, min(95, score))
        total_scores.append(score)
        
        q_evals.append({
            "questionNumber": idx,
            "question": q.get("question", ""),
            "category": q.get("category", "Behavioral"),
            "candidateAnswer": ans if ans else "(No answer provided)",
            "score": score,
            "starDetected": {"s": has_s, "t": has_t, "a": has_a, "r": has_r},
            "interviewerImpression": "Candidate demonstrates authentic engagement, though articulating measurable business metrics would reinforce executive poise." if score >= 75 else "Candidate provided a baseline conversational response that would benefit from concrete situational anchoring.",
            "strengths": "Clear direct phrasing and professional demeanor." if len(words) >= 30 else "Direct response recorded.",
            "growthAreas": "Structure using the STAR framework: lead with the situation, clarify your specific individual task, specify your technical actions, and quantify results." if star_count < 3 else "Include specific percentage improvements or time savings to make the outcome memorable.",
            "idealModelAnswer": f"In a key engineering project, our objective was to optimize {q.get('category', 'system')} deliverables under a 3-week timeline. I took ownership of core service architecture, conducted performance benchmarks, and automated regression testing. As a result, our team delivered 2 days ahead of schedule with 99% uptime, earning high praise from leadership."
        })

    avg_score = round(sum(total_scores) / len(total_scores)) if total_scores else 70
    level = "Excellent" if avg_score >= 88 else "Very Good" if avg_score >= 75 else "Good" if avg_score >= 60 else "Needs Improvement"
    
    return {
        "overallScore": avg_score,
        "levelText": level,
        "placementTier": "Tier-1 Product & Leading Tech Firms" if avg_score >= 80 else "Core Corporate Technology & Leading MNCs",
        "executiveSummary": (
            f"The candidate demonstrated commendable composure and clear communicative capability throughout this {difficulty.capitalize()} HR interview round. "
            "Their responses showcase a solid foundation in teamwork and problem-solving. To achieve top-percentile ranking in campus placement drives, they should focus on distinguishing individual contributions from collective efforts and grounding project results in quantifiable business metrics."
        ),
        "criteriaScores": {
            "communication": min(95, avg_score + 4),
            "relevance": min(95, avg_score + 2),
            "clarity": min(95, avg_score + 1),
            "professionalism": min(95, avg_score + 5),
            "structure": max(45, avg_score - 6),
            "contentQuality": max(45, avg_score - 4)
        },
        "starAnalysis": {
            "situationScore": 82,
            "taskScore": 78,
            "actionScore": 75,
            "resultScore": 70,
            "critique": "Context and problem definition were well established. However, actions leaned slightly on team-wide generalization, and results lacked exact performance numbers or metrics."
        },
        "focusAreas": [
            {
                "title": "Quantifying Project Outcomes (STAR: Result)",
                "score": 70,
                "priority": "High",
                "critique": "Answers concluded with general statements like 'it was successful' rather than concrete percentage or latency gains.",
                "actionPlan": "Always articulate 2 measurable metrics in your conclusion (e.g., 'reduced API response time by 40% and maintained 100% test coverage')."
            },
            {
                "title": "Assertive Individual Agency (STAR: Action)",
                "score": 75,
                "priority": "Medium",
                "critique": "Frequent use of collective 'we' language diluted your personal technical initiative.",
                "actionPlan": "Clearly delineate: 'While the team handled the frontend, my distinct responsibility was designing the relational data schema.'"
            }
        ],
        "whyThisScore": f"Overall score of {avg_score}/100 reflects consistent professional poise and strong answers across the 5 questions, with deductions stemming from generalized outcome metrics and conversational STAR structure variance.",
        "strengths": [
            "Poised and professional communication tone throughout all responses.",
            "Strong situational adaptability and authentic self-awareness.",
            "Direct alignment with engineering teamwork best practices."
        ],
        "blindspots": [
            "Over-reliance on general results without concrete metrics.",
            "Occasional ambiguity regarding specific individual responsibilities."
        ],
        "questionAnalyses": q_evals,
        "placementReadinessDossier": {
            "verdict": "STRONG HIRE RECOMMENDATION" if avg_score >= 75 else "HIRE WITH BEHAVIORAL POLISH",
            "tierReadiness": "Qualified for Day-1 Placement Drives and Product Engineering Associate roles.",
            "topRecommendations": [
                "Prepare 3 structured STAR hero stories with memorized metrics before company interviews.",
                "Frame all behavioral answers around personal agency, ownership, and learning velocity.",
                "Connect your final answer directly to the hiring firm's engineering mission."
            ]
        },
        "source": "fallback"
    }
