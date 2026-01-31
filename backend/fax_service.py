"""
Fax Service - Real implementation using iFax API
"""

import os
import httpx
from datetime import datetime
from typing import Optional
from dataclasses import dataclass

IFAX_API_KEY = os.getenv("IFAX_API_KEY")
IFAX_BASE_URL = "https://api.ifaxapp.com/v1"

PROPUBLICA_API_KEY = os.getenv("PROPUBLICA_API_KEY")
PROPUBLICA_BASE_URL = "https://api.propublica.org/congress/v1"


@dataclass
class Representative:
    bioguide_id: str
    name: str
    party: str
    state: str
    district: Optional[str]
    chamber: str
    phone: Optional[str]
    fax: Optional[str]
    office: Optional[str]
    contact_form: Optional[str]


@dataclass
class FaxResult:
    success: bool
    fax_id: Optional[str]
    status: str
    to: str
    pages: Optional[int]
    cost: Optional[float]
    error: Optional[str]


async def get_representative_fax(bioguide_id: str) -> Representative:
    """Get representative details including fax number from ProPublica"""
    if not PROPUBLICA_API_KEY:
        raise ValueError("PROPUBLICA_API_KEY environment variable is required")

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{PROPUBLICA_BASE_URL}/members/{bioguide_id}.json",
            headers={"X-API-Key": PROPUBLICA_API_KEY}
        )

        if response.status_code != 200:
            raise ValueError(f"ProPublica API error: {response.status_code}")

        data = response.json()
        member = data["results"][0]
        current_role = member.get("roles", [{}])[0] if member.get("roles") else {}

        return Representative(
            bioguide_id=member["id"],
            name=f"{member['first_name']} {member['last_name']}",
            party=member.get("current_party", ""),
            state=current_role.get("state", ""),
            district=current_role.get("district"),
            chamber=current_role.get("chamber", ""),
            phone=current_role.get("phone"),
            fax=current_role.get("fax"),
            office=current_role.get("office"),
            contact_form=current_role.get("contact_form")
        )


def generate_fax_content(
    recipient: Representative,
    subject: str,
    message: str,
    sender_name: str,
    sender_address: Optional[str] = None,
    sender_city: Optional[str] = None,
    sender_state: Optional[str] = None,
    sender_zip: Optional[str] = None,
    sender_phone: Optional[str] = None,
    sender_email: Optional[str] = None
) -> str:
    """Generate professional fax content"""

    date_str = datetime.now().strftime("%B %d, %Y")

    sender_location = ""
    if sender_city and sender_state:
        sender_location = f"{sender_city}, {sender_state}"
        if sender_zip:
            sender_location += f" {sender_zip}"

    content = f"""
================================================================================
                         CONSTITUENT CORRESPONDENCE
================================================================================

DATE:     {date_str}

TO:       The Honorable {recipient.name}
          United States {recipient.chamber.title()}
          {recipient.office or ''}
          Washington, DC

FROM:     {sender_name}
          {sender_address or ''}
          {sender_location}
          {f'Phone: {sender_phone}' if sender_phone else ''}
          {f'Email: {sender_email}' if sender_email else ''}

RE:       {subject}

================================================================================

Dear {recipient.chamber.title() if recipient.chamber == 'senate' else 'Representative'} {recipient.name.split()[-1]},

{message}

Respectfully,

{sender_name}
{sender_location}

================================================================================
Sent via BallotBridge - Empowering citizens to engage with their representatives
================================================================================
"""
    return content


async def send_fax(
    to_number: str,
    content: str,
    sender_name: Optional[str] = None,
    sender_email: Optional[str] = None
) -> FaxResult:
    """Send fax via iFax API"""
    if not IFAX_API_KEY:
        raise ValueError("IFAX_API_KEY environment variable is required. Sign up at https://www.ifaxapp.com/")

    # Clean fax number - remove non-digits except leading +
    clean_number = to_number.replace("-", "").replace("(", "").replace(")", "").replace(" ", "")
    if not clean_number.startswith("+"):
        if clean_number.startswith("1"):
            clean_number = "+" + clean_number
        else:
            clean_number = "+1" + clean_number

    async with httpx.AsyncClient() as client:
        # iFax API expects multipart form data
        files = {
            "fax_number": (None, clean_number),
            "document": ("message.txt", content.encode(), "text/plain"),
        }

        if sender_name:
            files["sender_name"] = (None, sender_name)
        if sender_email:
            files["sender_email"] = (None, sender_email)

        response = await client.post(
            f"{IFAX_BASE_URL}/fax/send",
            headers={"Authorization": f"Bearer {IFAX_API_KEY}"},
            files=files,
            timeout=60.0
        )

        if response.status_code == 200:
            data = response.json()
            return FaxResult(
                success=True,
                fax_id=data.get("fax_id") or data.get("id"),
                status=data.get("status", "queued"),
                to=clean_number,
                pages=data.get("pages"),
                cost=data.get("cost"),
                error=None
            )
        else:
            error_data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
            return FaxResult(
                success=False,
                fax_id=None,
                status="failed",
                to=clean_number,
                pages=None,
                cost=None,
                error=error_data.get("message") or error_data.get("error") or f"HTTP {response.status_code}"
            )


async def get_fax_status(fax_id: str) -> dict:
    """Check fax delivery status"""
    if not IFAX_API_KEY:
        raise ValueError("IFAX_API_KEY required")

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{IFAX_BASE_URL}/fax/{fax_id}",
            headers={"Authorization": f"Bearer {IFAX_API_KEY}"}
        )

        if response.status_code != 200:
            raise ValueError(f"iFax API error: {response.status_code}")

        data = response.json()
        return {
            "fax_id": data.get("fax_id") or data.get("id"),
            "status": data.get("status"),
            "to": data.get("fax_number"),
            "sent_at": data.get("sent_at"),
            "completed_at": data.get("completed_at"),
            "pages": data.get("pages"),
            "cost": data.get("cost"),
            "error": data.get("error_message")
        }


async def fax_representative(
    bioguide_id: str,
    subject: str,
    message: str,
    sender_name: str,
    sender_email: Optional[str] = None,
    sender_address: Optional[str] = None,
    sender_city: Optional[str] = None,
    sender_state: Optional[str] = None,
    sender_zip: Optional[str] = None,
    sender_phone: Optional[str] = None
) -> dict:
    """Send a fax to a representative by their bioguide ID"""

    # Get representative details
    rep = await get_representative_fax(bioguide_id)

    if not rep.fax:
        return {
            "success": False,
            "error": f"No fax number found for {rep.name}",
            "contact_form": rep.contact_form,
            "phone": rep.phone,
            "representative": {
                "name": rep.name,
                "party": rep.party,
                "state": rep.state,
                "chamber": rep.chamber
            }
        }

    # Generate fax content
    content = generate_fax_content(
        recipient=rep,
        subject=subject,
        message=message,
        sender_name=sender_name,
        sender_address=sender_address,
        sender_city=sender_city,
        sender_state=sender_state,
        sender_zip=sender_zip,
        sender_phone=sender_phone,
        sender_email=sender_email
    )

    # Send the fax
    result = await send_fax(
        to_number=rep.fax,
        content=content,
        sender_name=sender_name,
        sender_email=sender_email
    )

    return {
        "success": result.success,
        "fax_id": result.fax_id,
        "status": result.status,
        "pages": result.pages,
        "cost": result.cost,
        "error": result.error,
        "recipient": {
            "name": rep.name,
            "party": rep.party,
            "state": rep.state,
            "district": rep.district,
            "chamber": rep.chamber,
            "fax": rep.fax,
            "office": rep.office
        }
    }


def estimate_cost(pages: int = 1) -> dict:
    """Estimate fax cost"""
    cost_per_page = 0.01  # iFax pricing
    return {
        "pages": pages,
        "cost_per_page": cost_per_page,
        "total": round(pages * cost_per_page, 2),
        "currency": "USD"
    }
