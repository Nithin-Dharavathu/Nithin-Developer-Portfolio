import ast
import asyncio
import html
import json
import logging
import mimetypes
import os
import queue
import re
import threading
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, Depends, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware

from middleware import SecurityHeadersMiddleware
from middleware.rate_limit import RateLimiter, contact_rate_limiter

from database.session import get_db, test_connection
from database.models import ContactMessage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

MAX_REQUEST_SIZE = int(os.getenv("MAX_REQUEST_SIZE", "1048576"))

MAX_NAME_LENGTH = 100
MAX_EMAIL_LENGTH = 255
MAX_SUBJECT_LENGTH = 255
MAX_MESSAGE_LENGTH = 10000

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > MAX_REQUEST_SIZE:
            return JSONResponse(
                {"ok": False, "message": "Request too large."},
                status_code=413,
            )
        return await call_next(request)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    if test_connection():
        logger.info("Database connection successful.")
    else:
        logger.warning("Database connection failed - contact form will not work.")
    yield


app = FastAPI(title="Nithin Dharavathu - Portfolio", lifespan=lifespan)

app.add_middleware(RequestSizeLimitMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

mimetypes.add_type("image/webp", ".webp")
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/robots.txt", response_class=FileResponse)
async def robots():
    return FileResponse("static/robots.txt")


@app.get("/sitemap.xml", response_class=FileResponse)
async def sitemap():
    return FileResponse("static/sitemap.xml")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse("static/favicon.ico")


@app.exception_handler(404)
async def not_found(request: Request, _):
    return templates.TemplateResponse(request=request, name="404.html", status_code=404)


@app.get("/health")
async def health():
    db_ok = test_connection()
    return JSONResponse({
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
    })


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/skills", response_class=HTMLResponse)
async def skills(request: Request):
    return templates.TemplateResponse(request=request, name="skills.html")


@app.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request):
    return templates.TemplateResponse(request=request, name="privacy.html")


@app.get("/terms", response_class=HTMLResponse)
async def terms(request: Request):
    return templates.TemplateResponse(request=request, name="terms.html")


@app.post("/api/contact")
async def contact(
    request: Request,
    name: str = Form(""),
    email: str = Form(""),
    subject: str = Form(""),
    message: str = Form(""),
    db: Session = Depends(get_db),
):
    contact_rate_limiter.check(request)
    errors: list[str] = []

    name = name.strip()
    email = email.strip()
    subject = subject.strip()
    message = message.strip()

    if not name:
        errors.append("Name is required.")
    elif len(name) > MAX_NAME_LENGTH:
        errors.append(f"Name must be {MAX_NAME_LENGTH} characters or fewer.")

    if not email:
        errors.append("A valid email is required.")
    elif not EMAIL_REGEX.match(email):
        errors.append("A valid email is required.")
    elif len(email) > MAX_EMAIL_LENGTH:
        errors.append(f"Email must be {MAX_EMAIL_LENGTH} characters or fewer.")

    if not subject:
        errors.append("Subject is required.")
    elif len(subject) > MAX_SUBJECT_LENGTH:
        errors.append(f"Subject must be {MAX_SUBJECT_LENGTH} characters or fewer.")

    if not message:
        errors.append("Message is required.")
    elif len(message) > MAX_MESSAGE_LENGTH:
        errors.append(f"Message must be {MAX_MESSAGE_LENGTH} characters or fewer.")

    if errors:
        return JSONResponse({"ok": False, "errors": errors}, status_code=422)

    try:
        entry = ContactMessage(
            name=html.escape(name),
            email=html.escape(email),
            subject=html.escape(subject),
            message=html.escape(message),
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        logger.info("Contact message saved: id=%s", entry.id)
        return JSONResponse({"ok": True, "message": "Message sent successfully!"})
    except Exception:
        db.rollback()
        logger.exception("Failed to save contact message")
        return JSONResponse(
            {"ok": False, "message": "Something went wrong. Please try again."},
            status_code=500,
        )


MAX_CHAT_MESSAGE_LENGTH = 1000
chat_rate_limiter = RateLimiter(max_requests=20, window_seconds=60)
_chatbot_graph = None
_chatbot_lock = threading.Lock()


class ChatRequest(BaseModel):
    message: str = ""


def _get_chatbot_graph():
    """Load the compiled LangGraph from chatbot/chatbot.py without running its CLI loop."""
    global _chatbot_graph
    if _chatbot_graph is not None:
        return _chatbot_graph

    with _chatbot_lock:
        if _chatbot_graph is not None:
            return _chatbot_graph

        chatbot_path = BASE_DIR / "chatbot" / "chatbot.py"
        source = chatbot_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(chatbot_path))

        filtered_body = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "initial_state"
                for target in node.targets
            ):
                continue
            if isinstance(node, ast.For):
                continue
            filtered_body.append(node)

        tree.body = filtered_body
        ast.fix_missing_locations(tree)

        namespace: dict = {
            "__name__": "chatbot.chatbot",
            "__file__": str(chatbot_path),
        }
        exec(compile(tree, str(chatbot_path), "exec"), namespace)
        _chatbot_graph = namespace["chatbot"]
        return _chatbot_graph


@app.post("/api/chat")
async def chat(request: Request, payload: ChatRequest):
    chat_rate_limiter.check(request)
    user_message = payload.message.strip()

    if not user_message:
        return JSONResponse({"ok": False, "error": "Message is required."}, status_code=422)
    if len(user_message) > MAX_CHAT_MESSAGE_LENGTH:
        return JSONResponse(
            {"ok": False, "error": f"Message must be {MAX_CHAT_MESSAGE_LENGTH} characters or fewer."},
            status_code=422,
        )

    async def event_stream():
        chunk_queue: queue.Queue[tuple[str, str | None]] = queue.Queue()

        def run_graph() -> None:
            try:
                graph = _get_chatbot_graph()
                initial_state = {
                    "user_input": user_message,
                    "retrival_document": [],
                }
                for chunk, metadata in graph.stream(initial_state, stream_mode="messages"):
                    if metadata.get("langgraph_node") == "reply_bot":
                        content = getattr(chunk, "content", "")
                        if content:
                            chunk_queue.put(("chunk", str(content)))
                chunk_queue.put(("done", None))
            except Exception:
                logger.exception("Chatbot stream failed")
                chunk_queue.put(("error", "Unable to generate a response right now. Please try again."))

        worker = threading.Thread(target=run_graph, daemon=True)
        worker.start()

        while True:
            kind, value = await asyncio.to_thread(chunk_queue.get)
            if kind == "chunk":
                yield f"data: {json.dumps({'chunk': value})}\n\n"
            elif kind == "error":
                yield f"data: {json.dumps({'error': value})}\n\n"
                break
            else:
                yield f"data: {json.dumps({'done': True})}\n\n"
                break

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
