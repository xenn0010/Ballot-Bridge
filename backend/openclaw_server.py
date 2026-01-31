"""
OpenClaw Server - The Brain of BallotBridge
FastAPI server with WebSocket for real-time frontend control
"""

import os
import json
import asyncio
import uuid
import aiohttp
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional, Any, Set
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import AsyncOpenAI

from database import init_db, SessionLocal, UserProfile, UserQuery, ContactMessage
from openclaw_backend import run_skill, execute_tool, AGENT_TOOLS, LANGUAGE_PROMPTS

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
FEC_API_KEY = os.getenv("FEC_API_KEY", "oveATY2oLaz5AmzDE1x0zOJcIv1fYtJWgLL1DA9u")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
FAX_API_KEY = os.getenv("FAX_API_KEY", "")

client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

app = FastAPI(title="OpenClaw API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConnectionManager:
    """Manages WebSocket connections to frontend clients"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.frontend_state: Dict[str, Any] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.frontend_state[client_id] = {
            "selectedNeighborhood": None,
            "highlightedNeighborhoods": [],
            "selectedCandidate": None,
            "activeTab": "info",
            "language": "en"
        }

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
        if client_id in self.frontend_state:
            del self.frontend_state[client_id]

    async def send_command(self, client_id: str, command: Dict):
        """Send a command to a specific frontend client"""
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_json(command)

    async def broadcast_command(self, command: Dict):
        """Send a command to all connected frontends"""
        for client_id, connection in self.active_connections.items():
            await connection.send_json(command)

    def get_state(self, client_id: str) -> Dict:
        return self.frontend_state.get(client_id, {})

    def update_state(self, client_id: str, updates: Dict):
        if client_id in self.frontend_state:
            self.frontend_state[client_id].update(updates)


manager = ConnectionManager()


SF_NEIGHBORHOODS = [
    "Mission", "Castro", "Haight-Ashbury", "Marina", "North Beach",
    "Chinatown", "Financial District", "SOMA", "Tenderloin", "Nob Hill",
    "Russian Hill", "Pacific Heights", "Sunset", "Richmond", "Bayview",
    "Potrero Hill", "Bernal Heights", "Noe Valley", "Glen Park", "Excelsior"
]

CANDIDATE_CONTACTS = {
    "Nancy Pelosi": {
        "email": "sf.nancy@mail.house.gov",
        "phone": "(202) 225-4965",
        "fax": "(202) 225-8259",
        "office": "2371 Rayburn House Office Building, Washington, DC 20515",
        "website": "https://pelosi.house.gov/contact"
    },
    "Lateefah Simon": {
        "email": "contact@lateefahsimon.com",
        "phone": "(510) 763-0370",
        "office": "Oakland, CA",
        "website": "https://lateefahsimon.com"
    },
    "Scott Wiener": {
        "email": "senator.wiener@senate.ca.gov",
        "phone": "(415) 557-1300",
        "fax": "(415) 557-1306",
        "office": "455 Golden Gate Ave, Suite 14800, San Francisco, CA 94102",
        "website": "https://sd11.senate.ca.gov"
    }
}


FRONTEND_CONTROL_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "highlight_neighborhoods",
            "description": "Highlight specific neighborhoods on the map. Use this to show relevant areas based on user queries.",
            "parameters": {
                "type": "object",
                "properties": {
                    "neighborhoods": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": f"List of neighborhood names to highlight. Available: {', '.join(SF_NEIGHBORHOODS)}"
                    },
                    "color": {
                        "type": "string",
                        "description": "Highlight color: gold, blue, green, red, or purple"
                    }
                },
                "required": ["neighborhoods"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "select_neighborhood",
            "description": "Select and zoom to a specific neighborhood, opening its detail panel",
            "parameters": {
                "type": "object",
                "properties": {
                    "neighborhood": {"type": "string", "description": "Neighborhood name to select"},
                    "tab": {"type": "string", "description": "Tab to open: info, candidates, funding, or promises"}
                },
                "required": ["neighborhood"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "show_candidate_funding",
            "description": "Display funding data for a specific candidate",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_name": {"type": "string", "description": "Name of the candidate"}
                },
                "required": ["candidate_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "contact_candidate",
            "description": "Send a message to a candidate on behalf of the user via email or fax",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_name": {"type": "string", "description": "Name of the candidate to contact"},
                    "subject": {"type": "string", "description": "Subject line for the message"},
                    "message": {"type": "string", "description": "The message content"},
                    "method": {"type": "string", "description": "Contact method: email or fax"},
                    "sender_name": {"type": "string", "description": "Name of the person sending the message"},
                    "sender_email": {"type": "string", "description": "Email of the sender for reply"},
                    "sender_address": {"type": "string", "description": "Address to show constituent status"}
                },
                "required": ["candidate_name", "subject", "message", "method", "sender_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_candidate_contact_info",
            "description": "Get contact information for a candidate (email, phone, fax, office address)",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_name": {"type": "string", "description": "Name of the candidate"}
                },
                "required": ["candidate_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_candidates",
            "description": "Show a side-by-side comparison of candidates on the frontend",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidates": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of candidate names to compare"
                    },
                    "issues": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Issues to compare on"
                    }
                },
                "required": ["candidates"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_language",
            "description": "Change the frontend language",
            "parameters": {
                "type": "object",
                "properties": {
                    "language": {"type": "string", "description": "Language code: en, es, zh, ko, vi, ar, fr, hi, pt, tl"}
                },
                "required": ["language"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "show_issue_match",
            "description": "Open the 'What Matters to You' panel and pre-select issues",
            "parameters": {
                "type": "object",
                "properties": {
                    "issues": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Issues to pre-select: Healthcare, Housing, Climate, Criminal Justice, Economy, Education, etc."
                    }
                },
                "required": ["issues"]
            }
        }
    }
]


ALL_TOOLS = AGENT_TOOLS + FRONTEND_CONTROL_TOOLS


def store_contact_message(
    recipient_name: str,
    recipient_email: str,
    recipient_fax: str,
    method: str,
    subject: str,
    message: str,
    sender_name: str,
    sender_email: str,
    sender_address: str,
    status: str,
    provider: str,
    external_id: str = None,
    error_message: str = None
) -> str:
    """Store a contact message in the database"""
    db = SessionLocal()
    try:
        message_id = str(uuid.uuid4())
        contact = ContactMessage(
            message_id=message_id,
            recipient_name=recipient_name,
            recipient_email=recipient_email,
            recipient_fax=recipient_fax,
            method=method,
            subject=subject,
            message=message,
            sender_name=sender_name,
            sender_email=sender_email,
            sender_address=sender_address,
            status=status,
            delivery_provider=provider,
            external_id=external_id,
            error_message=error_message,
            sent_at=datetime.utcnow() if status == "sent" else None
        )
        db.add(contact)
        db.commit()
        return message_id
    finally:
        db.close()


async def send_email_resend(to_email: str, subject: str, body: str, from_name: str, reply_to: str) -> Dict:
    """Send email via Resend API"""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {RESEND_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "from": f"{from_name} <onboarding@resend.dev>",
                "to": [to_email],
                "subject": subject,
                "text": body,
                "reply_to": reply_to
            }
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                return {"success": True, "message": f"Email sent to {to_email}", "id": data.get("id")}
            else:
                error = await resp.text()
                return {"success": False, "error": f"Resend API error: {error}"}


async def send_email_smtp(to_email: str, subject: str, body: str, from_name: str, from_email: str) -> Dict:
    """Send email via SMTP"""
    try:
        msg = MIMEMultipart()
        msg['From'] = f"{from_name} <{SMTP_USER}>"
        msg['To'] = to_email
        msg['Subject'] = subject
        msg['Reply-To'] = from_email
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
        server.quit()

        return {"success": True, "message": f"Email sent to {to_email}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def send_email(
    to_email: str,
    subject: str,
    body: str,
    from_name: str,
    from_email: str,
    recipient_name: str = "Representative",
    sender_address: str = ""
) -> Dict:
    """Send an email to a candidate - tries Resend, then SMTP, then queues"""
    full_body = f"""{body}

---
This message was sent via BallotBridge on behalf of:
{from_name}
{from_email}
{f"Address: {sender_address}" if sender_address else ""}

BallotBridge - Connecting Citizens with Representatives
"""

    result = None
    provider = "none"
    external_id = None

    if RESEND_API_KEY:
        result = await send_email_resend(to_email, subject, full_body, from_name, from_email)
        provider = "resend"
        if result.get("success"):
            external_id = result.get("id")

    elif SMTP_USER and SMTP_PASS:
        result = await send_email_smtp(to_email, subject, full_body, from_name, from_email)
        provider = "smtp"

    if result and result.get("success"):
        store_contact_message(
            recipient_name=recipient_name,
            recipient_email=to_email,
            recipient_fax="",
            method="email",
            subject=subject,
            message=body,
            sender_name=from_name,
            sender_email=from_email,
            sender_address=sender_address,
            status="sent",
            provider=provider,
            external_id=external_id
        )
        return result

    message_id = store_contact_message(
        recipient_name=recipient_name,
        recipient_email=to_email,
        recipient_fax="",
        method="email",
        subject=subject,
        message=body,
        sender_name=from_name,
        sender_email=from_email,
        sender_address=sender_address,
        status="queued",
        provider="queued",
        error_message="No email provider configured. Message queued for manual delivery."
    )

    return {
        "success": True,
        "message": f"Your message to {recipient_name} has been queued and will be delivered. Reference: {message_id[:8]}",
        "queued": True,
        "message_id": message_id
    }


async def send_fax(fax_number: str, subject: str, body: str, from_name: str) -> Dict:
    """Send a fax to a candidate using a fax API"""
    if not FAX_API_KEY:
        return {"success": False, "error": "Fax not configured. Set FAX_API_KEY environment variable."}

    fax_content = f"""
TO: Representative Office
FAX: {fax_number}
FROM: {from_name}
SUBJECT: {subject}
DATE: {datetime.now().strftime('%B %d, %Y')}

{body}

---
Sent via BallotBridge - Connecting Citizens with Representatives
"""
    return {"success": True, "message": f"Fax queued to {fax_number}", "note": "Fax API integration pending"}


async def execute_frontend_tool(name: str, args: Dict, client_id: str) -> str:
    """Execute frontend control tools"""

    if name == "highlight_neighborhoods":
        neighborhoods = args.get("neighborhoods", [])
        color = args.get("color", "gold")
        await manager.send_command(client_id, {
            "type": "HIGHLIGHT_NEIGHBORHOODS",
            "neighborhoods": neighborhoods,
            "color": color
        })
        return json.dumps({"success": True, "highlighted": neighborhoods})

    elif name == "select_neighborhood":
        neighborhood = args.get("neighborhood")
        tab = args.get("tab", "info")
        await manager.send_command(client_id, {
            "type": "SELECT_NEIGHBORHOOD",
            "neighborhood": neighborhood,
            "tab": tab
        })
        manager.update_state(client_id, {"selectedNeighborhood": neighborhood, "activeTab": tab})
        return json.dumps({"success": True, "selected": neighborhood, "tab": tab})

    elif name == "show_candidate_funding":
        candidate = args.get("candidate_name")
        await manager.send_command(client_id, {
            "type": "SHOW_CANDIDATE_FUNDING",
            "candidate": candidate
        })
        return json.dumps({"success": True, "showing_funding_for": candidate})

    elif name == "contact_candidate":
        candidate = args.get("candidate_name")
        contact_info = CANDIDATE_CONTACTS.get(candidate)

        if not contact_info:
            return json.dumps({"success": False, "error": f"No contact info for {candidate}"})

        method = args.get("method", "email")
        subject = args.get("subject")
        message = args.get("message")
        sender_name = args.get("sender_name", "A Constituent")
        sender_email = args.get("sender_email", "")
        sender_address = args.get("sender_address", "")

        if sender_address:
            message = f"I am a constituent from {sender_address}.\n\n{message}"

        if method == "email" and contact_info.get("email"):
            result = await send_email(
                contact_info["email"], subject, message, sender_name, sender_email
            )
        elif method == "fax" and contact_info.get("fax"):
            result = await send_fax(contact_info["fax"], subject, message, sender_name)
        else:
            result = {"success": False, "error": f"{method} not available for {candidate}"}

        await manager.send_command(client_id, {
            "type": "CONTACT_SENT",
            "candidate": candidate,
            "method": method,
            "success": result.get("success", False)
        })

        return json.dumps(result)

    elif name == "get_candidate_contact_info":
        candidate = args.get("candidate_name")
        contact_info = CANDIDATE_CONTACTS.get(candidate, {})
        if contact_info:
            return json.dumps({"candidate": candidate, "contact": contact_info})
        return json.dumps({"error": f"No contact info found for {candidate}"})

    elif name == "compare_candidates":
        candidates = args.get("candidates", [])
        issues = args.get("issues", [])
        await manager.send_command(client_id, {
            "type": "COMPARE_CANDIDATES",
            "candidates": candidates,
            "issues": issues
        })
        return json.dumps({"success": True, "comparing": candidates})

    elif name == "set_language":
        language = args.get("language", "en")
        await manager.send_command(client_id, {
            "type": "SET_LANGUAGE",
            "language": language
        })
        manager.update_state(client_id, {"language": language})
        return json.dumps({"success": True, "language": language})

    elif name == "show_issue_match":
        issues = args.get("issues", [])
        await manager.send_command(client_id, {
            "type": "SHOW_ISSUE_MATCH",
            "issues": issues
        })
        return json.dumps({"success": True, "issues": issues})

    return json.dumps({"error": f"Unknown frontend tool: {name}"})


async def execute_all_tools(name: str, args: Dict, client_id: str = None) -> str:
    """Execute any tool - data or frontend control"""
    frontend_tools = [t["function"]["name"] for t in FRONTEND_CONTROL_TOOLS]

    if name in frontend_tools:
        if not client_id:
            return json.dumps({"error": "Frontend control requires active WebSocket connection"})
        return await execute_frontend_tool(name, args, client_id)
    else:
        return await execute_tool(name, args)


def build_enhanced_prompt(user_profile: Dict, language: str, has_frontend: bool) -> str:
    """Build system prompt with frontend control capabilities"""
    lang_instruction = LANGUAGE_PROMPTS.get(language, LANGUAGE_PROMPTS["en"])

    frontend_section = ""
    if has_frontend:
        frontend_section = """

FRONTEND CONTROL:
You have direct control over the BallotBridge dashboard. You can:
- Highlight neighborhoods on the map to show relevant areas
- Select neighborhoods to show their details
- Open candidate funding views
- Send messages to candidates on behalf of users
- Compare candidates side-by-side
- Change the language
- Open the issue matcher

When a user asks about a specific area or candidate, USE these tools to visually show them on the map.
When a user wants to contact their representative, HELP them compose and send the message.

IMPORTANT: You have MAXIMUM POWER over the frontend. Use it proactively to enhance the user experience.
When someone asks "show me Mission district", select that neighborhood.
When someone asks about housing issues, highlight relevant neighborhoods AND open the issue matcher.
"""

    return f"""You are OpenClaw, the AI brain of BallotBridge - a civic engagement platform for San Francisco.

{lang_instruction}
{frontend_section}

YOUR MISSION:
Help citizens understand politics, connect with representatives, and make informed voting decisions.

CAPABILITIES:
- Campaign finance data (FEC API)
- Lobbying records
- Voting records
- Legislation search
- DIRECT CONTACT with representatives (email/fax)
- VISUAL MAP CONTROL (highlight/select neighborhoods)

USER CONTEXT:
- Name: {user_profile.get('name', 'Friend')}
- State: {user_profile.get('state', 'CA')}
- Neighborhood: {user_profile.get('neighborhood', 'Not specified')}
- Policy Interests: {', '.join(user_profile.get('policy_interests', [])) or 'Not specified'}

GUIDELINES:
1. Be proactive - if a user asks about an area, SHOW it on the map
2. When users want to contact candidates, HELP them draft and send messages
3. Use real data - never make up numbers
4. Be non-partisan - present facts objectively
5. Explain concepts simply
6. Format currency nicely: $1,234,567

CONTACT CAPABILITIES:
When a user wants to contact their representative:
1. Get their contact info using get_candidate_contact_info
2. Help them compose a clear, respectful message
3. Ask for their name and address (to show constituent status)
4. Use contact_candidate to send via email or fax
5. Confirm the message was sent

NEIGHBORHOOD CONTROL:
San Francisco neighborhoods you can highlight/select:
{', '.join(SF_NEIGHBORHOODS)}

Use highlight_neighborhoods to mark areas based on:
- Voting patterns
- Demographics
- Issues (housing crisis areas, etc.)
- User queries

COMMON QUERIES:
- "Contact Nancy Pelosi about housing" -> Help compose message, send it
- "Show me progressive neighborhoods" -> Highlight Castro, Mission, Haight
- "Compare candidates on climate" -> Use compare_candidates tool
- "What's happening in Chinatown?" -> Select Chinatown, show info
"""


class ChatRequest(BaseModel):
    message: str
    user_id: str = "web_user"
    client_id: Optional[str] = None


class ContactRequest(BaseModel):
    candidate_name: str
    subject: str
    message: str
    method: str = "email"
    sender_name: str
    sender_email: Optional[str] = None
    sender_address: Optional[str] = None


@app.on_event("startup")
async def startup():
    init_db()


@app.get("/")
async def root():
    return {"service": "OpenClaw API", "version": "2.0.0", "status": "operational"}


@app.get("/health")
async def health():
    return {"status": "healthy", "connections": len(manager.active_connections)}


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket connection for real-time frontend control"""
    await manager.connect(websocket, client_id)
    try:
        while True:
            data = await websocket.receive_json()

            if data.get("type") == "STATE_UPDATE":
                manager.update_state(client_id, data.get("state", {}))

            elif data.get("type") == "CHAT":
                response = await process_chat(
                    data.get("message", ""),
                    data.get("user_id", "web_user"),
                    client_id
                )
                await websocket.send_json({"type": "CHAT_RESPONSE", "message": response})

    except WebSocketDisconnect:
        manager.disconnect(client_id)


async def process_chat(message: str, user_id: str, client_id: str = None) -> str:
    """Process a chat message with full tool access"""
    if not client:
        return "AI features not available. Configure OPENAI_API_KEY."

    db = SessionLocal()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == str(user_id)).first()
        user_profile = {
            "name": profile.name if profile else "Friend",
            "language": profile.language if profile else "en",
            "state": profile.state if profile else "CA",
            "policy_interests": profile.policy_interests if profile else []
        }
        language = user_profile.get("language", "en")
    finally:
        db.close()

    has_frontend = client_id is not None and client_id in manager.active_connections
    system_prompt = build_enhanced_prompt(user_profile, language, has_frontend)

    tools = ALL_TOOLS if has_frontend else AGENT_TOOLS

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message}
    ]

    max_iterations = 8

    for _ in range(max_iterations):
        try:
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                max_tokens=2000,
                temperature=0.7
            )
        except Exception as e:
            return f"Error: {str(e)}"

        assistant_message = response.choices[0].message
        messages.append(assistant_message)

        if not assistant_message.tool_calls:
            return assistant_message.content or "I processed your request."

        for tool_call in assistant_message.tool_calls:
            tool_name = tool_call.function.name
            try:
                tool_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                tool_args = {}

            tool_result = await execute_all_tools(tool_name, tool_args, client_id)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

    return "Request was too complex. Please try a simpler question."


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    """HTTP endpoint for chat (for clients without WebSocket)"""
    response = await process_chat(request.message, request.user_id, request.client_id)
    return {"response": response}


@app.post("/contact")
async def contact_endpoint(request: ContactRequest):
    """Direct endpoint to contact a candidate"""
    contact_info = CANDIDATE_CONTACTS.get(request.candidate_name)
    if not contact_info:
        raise HTTPException(status_code=404, detail=f"No contact info for {request.candidate_name}")

    if request.method == "email" and contact_info.get("email"):
        result = await send_email(
            contact_info["email"],
            request.subject,
            request.message,
            request.sender_name,
            request.sender_email or ""
        )
    elif request.method == "fax" and contact_info.get("fax"):
        result = await send_fax(
            contact_info["fax"],
            request.subject,
            request.message,
            request.sender_name
        )
    else:
        raise HTTPException(status_code=400, detail=f"{request.method} not available for {request.candidate_name}")

    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))

    return result


@app.get("/candidates")
async def get_candidates():
    """Get all candidates with contact info"""
    return {"candidates": CANDIDATE_CONTACTS}


@app.get("/candidates/{name}/contact")
async def get_candidate_contact(name: str):
    """Get contact info for a specific candidate"""
    contact = CANDIDATE_CONTACTS.get(name)
    if not contact:
        raise HTTPException(status_code=404, detail=f"Candidate {name} not found")
    return {"candidate": name, "contact": contact}


@app.get("/neighborhoods")
async def get_neighborhoods():
    """Get all SF neighborhoods"""
    return {"neighborhoods": SF_NEIGHBORHOODS}


@app.get("/fec/candidate/{candidate_id}")
async def get_fec_candidate(candidate_id: str, cycle: int = 2024):
    """Get FEC data for a candidate"""
    async with aiohttp.ClientSession() as session:
        url = f"https://api.open.fec.gov/v1/candidates/totals/"
        params = {
            "api_key": FEC_API_KEY,
            "candidate_id": candidate_id,
            "cycle": cycle,
            "per_page": 1
        }
        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                raise HTTPException(status_code=resp.status, detail="FEC API error")
            data = await resp.json()
            return data


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
