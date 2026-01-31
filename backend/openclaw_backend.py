"""
OpenClaw Backend Service for BallotBridge
Runs as the central AI agent handling all political data queries
"""

import os
import json
import asyncio
import subprocess
from typing import Dict, List, Optional, Any
from openai import AsyncOpenAI
from datetime import datetime

from database import init_db, SessionLocal, UserProfile, UserQuery

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BALLOTBRIDGE_CLI = os.path.join(PROJECT_ROOT, "skills", "ballotbridge", "bin", "ballotbridge.js")

client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


async def run_skill(command: str, *args, **kwargs) -> Dict:
    """Execute BallotBridge skill command via CLI"""
    cmd = ["node", BALLOTBRIDGE_CLI, command]

    for arg in args:
        if arg:
            cmd.append(str(arg))

    for key, value in kwargs.items():
        if value is not None:
            cmd.append(f"--{key.replace('_', '-')}")
            cmd.append(str(value))

    env = os.environ.copy()

    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            cwd=PROJECT_ROOT
        )
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30)

        if process.returncode != 0:
            error_msg = stderr.decode().strip() if stderr else "Command failed"
            return {"error": error_msg}

        output = stdout.decode().strip()
        if output:
            return json.loads(output)
        return {"results": []}
    except asyncio.TimeoutError:
        return {"error": "Request timed out"}
    except json.JSONDecodeError as e:
        return {"error": f"Invalid response format", "raw": stdout.decode() if stdout else ""}
    except FileNotFoundError:
        return {"error": "BallotBridge skill not found. Run: npm install in skills/ballotbridge"}
    except Exception as e:
        return {"error": str(e)}


AGENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_politician",
            "description": "Search for a politician/candidate by name to get their ID and basic info",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Politician's name"},
                    "state": {"type": "string", "description": "Two-letter state code"},
                    "party": {"type": "string", "description": "Party: DEM, REP, or other"}
                },
                "required": ["name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_campaign_finance",
            "description": "Get campaign finance totals for a candidate (money raised, spent, cash on hand)",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string", "description": "FEC candidate ID (e.g., P60007168)"}
                },
                "required": ["candidate_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_donors",
            "description": "Get top individual donors to a candidate",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string", "description": "FEC candidate ID"},
                    "limit": {"type": "integer", "description": "Number of donors (default 10)"}
                },
                "required": ["candidate_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_pac_money",
            "description": "Get PAC/committee contributions to a candidate",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string", "description": "FEC candidate ID"},
                    "limit": {"type": "integer", "description": "Number of PACs (default 10)"}
                },
                "required": ["candidate_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_lobbying",
            "description": "Search lobbying filings by company, client, or industry",
            "parameters": {
                "type": "object",
                "properties": {
                    "company": {"type": "string", "description": "Company or client name"},
                    "issue": {"type": "string", "description": "Issue code (HCR, TAX, DEF, ENV, etc.)"},
                    "year": {"type": "integer", "description": "Filing year"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_voting_record",
            "description": "Get voting record for a member of Congress",
            "parameters": {
                "type": "object",
                "properties": {
                    "bioguide_id": {"type": "string", "description": "Bioguide ID of the member"},
                    "limit": {"type": "integer", "description": "Number of votes (default 10)"}
                },
                "required": ["bioguide_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_bills",
            "description": "Search for legislation/bills in Congress",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search term"},
                    "congress": {"type": "integer", "description": "Congress number (default 118)"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "find_employer_donations",
            "description": "Find political donations from employees of a company",
            "parameters": {
                "type": "object",
                "properties": {
                    "employer": {"type": "string", "description": "Company name"}
                },
                "required": ["employer"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_member_info",
            "description": "Get detailed info about a member of Congress",
            "parameters": {
                "type": "object",
                "properties": {
                    "bioguide_id": {"type": "string", "description": "Bioguide ID"}
                },
                "required": ["bioguide_id"]
            }
        }
    }
]


async def execute_tool(name: str, args: Dict) -> str:
    """Execute a tool and return JSON result as string"""
    result = None

    if name == "search_politician":
        result = await run_skill("candidate", "search", args["name"],
                                 state=args.get("state"), party=args.get("party"))

    elif name == "get_campaign_finance":
        result = await run_skill("candidate", "totals", args["candidate_id"])

    elif name == "get_donors":
        result = await run_skill("contributions", args["candidate_id"],
                                 limit=args.get("limit", 10))

    elif name == "get_pac_money":
        result = await run_skill("pac", args["candidate_id"],
                                 limit=args.get("limit", 10))

    elif name == "search_lobbying":
        if args.get("company"):
            result = await run_skill("lobbying", "client", args["company"])
        elif args.get("issue"):
            result = await run_skill("lobbying", "issue", args["issue"])
        else:
            result = await run_skill("lobbying", "search", year=args.get("year"))

    elif name == "get_voting_record":
        result = await run_skill("member", "votes", args["bioguide_id"],
                                 limit=args.get("limit", 10))

    elif name == "search_bills":
        result = await run_skill("bill", "search", args["query"],
                                 congress=args.get("congress", 118))

    elif name == "find_employer_donations":
        result = await run_skill("donors", employer=args["employer"])

    elif name == "get_member_info":
        result = await run_skill("member", "info", args["bioguide_id"])

    else:
        result = {"error": f"Unknown tool: {name}"}

    return json.dumps(result, default=str)


LANGUAGE_PROMPTS = {
    "en": "Respond in English.",
    "es": "Responde en espanol. Usa terminos politicos apropiados en espanol.",
    "zh": "用中文回答。使用适当的政治术语。",
    "vi": "Tra loi bang tieng Viet.",
    "ko": "한국어로 답변하세요.",
    "ar": "أجب بالعربية.",
    "fr": "Repondez en francais.",
    "hi": "हिंदी में जवाब दें।",
    "pt": "Responda em portugues.",
    "tl": "Sumagot sa Tagalog."
}


def build_agent_prompt(user_profile: Dict, language: str = "en") -> str:
    """Build the system prompt for the OpenClaw agent"""

    lang_instruction = LANGUAGE_PROMPTS.get(language, LANGUAGE_PROMPTS["en"])

    return f"""You are BallotBridge, an AI civic engagement assistant that helps people understand American politics and democracy.

{lang_instruction}

YOUR MISSION:
Help citizens understand who funds politicians, how money influences policy, and how to engage with their representatives. Be factual, non-partisan, and educational.

AVAILABLE DATA:
- Campaign finance (FEC): Who donates to politicians, PAC contributions, spending
- Lobbying records: Which companies lobby Congress and on what issues
- Voting records: How members of Congress vote on bills
- Legislation: Bill text, status, sponsors

USER CONTEXT:
- Name: {user_profile.get('name', 'Friend')}
- State: {user_profile.get('state', 'Not specified')}
- Policy Interests: {', '.join(user_profile.get('policy_interests', [])) or 'Not specified'}

GUIDELINES:
1. Always use tools to fetch real data - never make up numbers
2. Format currency nicely: $1,234,567
3. Highlight potential conflicts of interest when showing donor data
4. Explain political concepts simply
5. Keep responses under 3500 characters for Telegram
6. Be non-partisan - present facts without political bias
7. When a user asks about a politician, show:
   - Basic info (party, office, state)
   - Total raised and spent
   - Top donors if relevant
   - Any notable PAC contributions

COMMON QUERIES:
- "Who funds [politician]?" -> search_politician, then get_campaign_finance and get_donors
- "Show me [company] lobbying" -> search_lobbying
- "How did [politician] vote on [issue]?" -> get_voting_record
- "What is [political term]?" -> Explain clearly without needing tools"""


async def process_message(
    user_id: str,
    message: str,
    user_profile: Dict,
    language: str = "en"
) -> str:
    """Process a user message through the OpenClaw agent"""

    if not client:
        return "AI features are not available. Please configure OPENAI_API_KEY."

    system_prompt = build_agent_prompt(user_profile, language)

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": message}
    ]

    max_iterations = 6

    for iteration in range(max_iterations):
        try:
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                tools=AGENT_TOOLS,
                tool_choice="auto",
                max_tokens=2000,
                temperature=0.7
            )
        except Exception as e:
            return f"Error communicating with AI: {str(e)}"

        assistant_message = response.choices[0].message
        messages.append(assistant_message)

        if not assistant_message.tool_calls:
            return assistant_message.content or "I processed your request but couldn't generate a response."

        for tool_call in assistant_message.tool_calls:
            tool_name = tool_call.function.name
            try:
                tool_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                tool_args = {}

            tool_result = await execute_tool(tool_name, tool_args)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

    return "I ran into complexity processing this request. Please try a simpler question."


def get_user_profile(user_id: str) -> Dict:
    """Get user profile from database"""
    db = SessionLocal()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == str(user_id)).first()
        if profile:
            return {
                "name": profile.name or "Friend",
                "language": profile.language or "en",
                "state": profile.state,
                "policy_interests": profile.policy_interests or [],
                "onboarding_complete": profile.onboarding_complete
            }
        return {"name": "Friend", "language": "en", "state": None, "policy_interests": []}
    finally:
        db.close()


def log_query(user_id: str, query_text: str, query_type: str = "ai_query"):
    """Log query to database"""
    db = SessionLocal()
    try:
        db.add(UserQuery(
            user_id=str(user_id),
            platform="telegram",
            query_type=query_type,
            query_text=query_text
        ))
        db.commit()
    finally:
        db.close()


async def handle_query(user_id: str, message: str) -> str:
    """Main entry point for handling user queries"""
    profile = get_user_profile(user_id)
    language = profile.get("language", "en")

    log_query(user_id, message)

    response = await process_message(
        user_id=user_id,
        message=message,
        user_profile=profile,
        language=language
    )

    if len(response) > 4000:
        response = response[:3997] + "..."

    return response


if __name__ == "__main__":
    import sys

    async def test():
        init_db()

        test_queries = [
            "Who funds Bernie Sanders?",
            "Show me Amazon's lobbying",
            "What is a Super PAC?"
        ]

        for query in test_queries:
            print(f"\n{'='*50}")
            print(f"Query: {query}")
            print('='*50)

            result = await handle_query("test_user", query)
            print(result)

    asyncio.run(test())
