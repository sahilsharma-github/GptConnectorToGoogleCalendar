from fastapi import FastAPI, HTTPException
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timedelta, timezone
import os
import json
import logging
import traceback
# Google  Calendar API credentials   
# Google imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.discovery import build as gbuild
from googleapiclient.errors import HttpError

# ---------- Request model for Events ----------
class AddEventRequest(BaseModel):
    summary: str = Field(..., description="Event title or name")
    start_iso: str = Field(..., description="ISO 8601 start time (e.g. 2025-11-06T19:30:00+05:30)")
    end_iso: str = Field(..., description="ISO 8601 end time")
    timezone: Optional[str] = Field("Asia/Kolkata", description="IANA timezone identifier (e.g. America/New_York, Asia/Kolkata, Europe/London)")
    description: Optional[str] = Field(None, description="Event description or notes")
    location: Optional[str] = Field(None, description="Event location or venue address")
    event_type: Optional[str] = Field("Event", description="Type of event: 'Event' or 'Task'")

# --- Request model for tasks ---
class AddTaskRequest(BaseModel):
    title: str = Field(..., description="Task title or name")
    notes: Optional[str] = Field(None, description="Task notes or description")
    due_iso: Optional[str] = Field(None, description="Due date in RFC3339 format (e.g. 2025-11-06T20:00:00+05:30)")
    tasklist_id: Optional[str] = Field("@default", description="Task list ID. Use '@default' for default task list")

# ========== Google Calendar Setup ==========
SCOPES = [
  "https://www.googleapis.com/auth/calendar",
  "https://www.googleapis.com/auth/tasks"
]

def getGoogleCalendarCreds():
    creds = None
    # Load saved token if present
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    # If no valid creds, run the local OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # refresh silently
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(
                host="localhost",
                port=0,  # auto-pick a free port
                open_browser=True,
                authorization_prompt_message="Please authorize access to your Google Calendar: {url}",
                # OPTION A: auto-close the tab after success:
                # success_message="<html><body><p>Authenticated! This tab will close automatically.</p><script>window.close();</script></body></html>",
                # OPTION B: redirect to your FastAPI docs after success:
                success_message="<html><body><p>Authenticated! Redirecting…</p><script>window.location.href='http://127.0.0.1:8000/docs';</script></body></html>",
                redirect_uri_trailing_slash=False,
            )

        # Persist token for next runs
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return creds

def get_tasks_service():
    creds = getGoogleCalendarCreds()
    service = gbuild("tasks", "v1", credentials=creds)
    return service

def get_calendar_service():
    creds = getGoogleCalendarCreds()
    service = build("calendar", "v3", credentials=creds)
    return service

# ---------- FastAPI Setup ----------
app = FastAPI(
    title="Google Calendar API",
    version="0.1",
    description="API for managing Google Calendar events and tasks. Integrates with Google Calendar and Tasks APIs to create, list, and manage calendar events and tasks.",
    debug=True
)
print('hi')
# ---------- Endpoint ----------
@app.get("/", tags=["Health"])
def root():
    """Health check endpoint"""
    return {"message": "Server is running ✅"}

@app.get("/openapi.json", tags=["OpenAPI"], include_in_schema=False)
def get_openapi_json():
    """Export OpenAPI specification for Custom GPT integration"""
    return get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

@app.on_event("startup")
def save_openapi_spec():
    """Save OpenAPI spec to file on server startup"""
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    with open("openapi.json", "w") as f:
        json.dump(openapi_schema, f, indent=2)
    print("✅ OpenAPI spec saved to openapi.json")

logger = logging.getLogger("uvicorn.error")

def raise_google_http(e: HttpError):
    # Status code from Google
    status = getattr(e, "resp", None).status if getattr(e, "resp", None) else 500

    # Body from Google
    content = getattr(e, "content", b"")
    try:
        detail = json.loads(content.decode() if isinstance(content, (bytes, bytearray)) else str(content))
    except Exception:
        detail = {"raw": content.decode() if isinstance(content, (bytes, bytearray)) else str(content)}

    # Log full traceback + Google body to server console
    logger.error("Google API error (%s): %s", status, detail)
    logger.error("Traceback:\n%s", traceback.format_exc())

    # Return the Google status + body to the client
    raise HTTPException(status_code=status, detail=detail)

@app.post(
    "/add_event",
    summary="Create a calendar event",
    description="Adds a new event to the user's Google Calendar. The event will appear in their primary calendar with the specified start and end times, description, and location.",
    tags=["Events"],
    response_description="Event created successfully with event ID, HTML link, and summary"
)
def add_event(req: AddEventRequest):
    print("Msg Received:", req.dict())

    try:
        # Create Google Calendar service
        service = get_calendar_service()

        # Build event payload
        event = {
            "summary": req.summary,
            "description": req.description,
            "location": req.location,
            "start": {
                "dateTime": req.start_iso,
                "timeZone": req.timezone
            },
            "end": {
                "dateTime": req.end_iso,
                "timeZone": req.timezone
            }
        }

        # Insert event into primary calendar
        created_event = service.events().insert(calendarId="primary", body=event).execute()

        return {
            "status": "success",
            "eventId": created_event.get("id"),
            "htmlLink": created_event.get("htmlLink"),
            "summary": created_event.get("summary")
        }

    except HttpError as e:
        raise_google_http(e)
    except Exception as e:
        logger.exception("Unexpected error in /add_task")
        raise HTTPException(status_code=500, detail=str(e))
@app.get(
    "/list_events",
    summary="List upcoming calendar events",
    description="Retrieves upcoming events from the user's Google Calendar within the specified time window. Events are ordered by start time.",
    tags=["Events"],
    response_description="List of events with details including ID, summary, start/end times, and HTML link"
)
def list_events(
    max_results: int = 20,
    hours_ahead: int = 48
):
    try:
        service = get_calendar_service()
        now = datetime.now(timezone.utc).isoformat()
        end = (datetime.now(timezone.utc) + timedelta(hours=hours_ahead)).isoformat()
        events_result = service.events().list(
            calendarId="primary",
            timeMin=now,
            timeMax=end,
            maxResults=max_results,
            singleEvents=True,
            orderBy="startTime"
        ).execute()
        events = events_result.get("items", [])
        # Return a compact view
        out = []
        for e in events:
            out.append({
                "id": e.get("id"),
                "summary": e.get("summary"),
                "start": e.get("start", {}),
                "end": e.get("end", {}),
                "htmlLink": e.get("htmlLink")
            })
        return {"status": "success", "events": out}
    except HttpError as e:
        raise_google_http(e)
    except Exception as e:
        logger.exception("Unexpected error in /add_task")
        raise HTTPException(status_code=500, detail=str(e))

@app.post(
    "/add_task",
    summary="Create a task",
    description="Adds a new task to Google Tasks. Tasks can appear in Google Calendar and the Tasks app. Tasks can have a due date and notes.",
    tags=["Tasks"],
    response_description="Task created successfully with task ID, title, due date, and self link"
)
def add_task(req: AddTaskRequest):
    try:
        service = get_tasks_service()

        body = { "title": req.title }
        if req.notes: body["notes"] = req.notes
        if req.due_iso:
            # Tasks API expects RFC3339; Google recommends UTC or with offset
            body["due"] = req.due_iso
            body["start"] = req.due_iso #THis has no effect https://issuetracker.google.com/issues/128979662?pli=1

        created = service.tasks().insert(tasklist=req.tasklist_id, body=body).execute()
        return {
            "status": "success",
            "taskId": created.get("id"),
            "title": created.get("title"),
            "due": created.get("due"),
            "selfLink": created.get("selfLink")
        }
    except HttpError as e:
        raise_google_http(e)
    except Exception as e:
        logger.exception("Unexpected error in /add_task")
        raise HTTPException(status_code=500, detail=str(e))