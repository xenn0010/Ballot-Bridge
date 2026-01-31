"""
OpenClaw Agent Integration for BallotBridge Telegram Bot
Uses the BallotBridge skill via CLI and OpenClaw for AI reasoning
"""

import os
import json
import asyncio
import subprocess
from typing import Dict, List, Optional, Any
from openai import AsyncOpenAI

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
BALLOTBRIDGE_CLI = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "skills", "ballotbridge", "bin", "ballotbridge.js"
)

client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


async def run_ballotbridge_command(command: str, *args, **kwargs) -> Dict:
    """Execute a BallotBridge CLI command and return JSON result"""
    cmd = ["node", BALLOTBRIDGE_CLI, command]

    for arg in args:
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
            env=env
        )
        stdout, stderr = await process.communicate()

        if process.returncode != 0:
            error_msg = stderr.decode().strip() if stderr else "Unknown error"
            return {"error": error_msg}

        output = stdout.decode().strip()
        if output:
            return json.loads(output)
        return {"results": []}
    except json.JSONDecodeError as e:
        return {"error": f"Failed to parse JSON: {e}", "raw": stdout.decode() if stdout else ""}
    except Exception as e:
        return {"error": str(e)}


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_candidate",
            "description": "Search for a political candidate by name",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Candidate name to search"},
                    "state": {"type": "string", "description": "Two-letter state code (optional)"},
                    "party": {"type": "string", "description": "Party: DEM, REP, or other (optional)"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_candidate_finances",
            "description": "Get campaign finance totals for a candidate",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string", "description": "FEC candidate ID"}
                },
                "required": ["candidate_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_donors",
            "description": "Get top individual donors to a candidate",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string", "description": "FEC candidate ID"},
                    "limit": {"type": "integer", "description": "Number of donors to return"}
                },
                "required": ["candidate_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_pac_contributions",
            "description": "Get PAC contributions to a candidate",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_id": {"type": "string", "description": "FEC candidate ID"},
                    "limit": {"type": "integer", "description": "Number of PACs to return"}
                },
                "required": ["candidate_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_lobbying",
            "description": "Search lobbying filings by company or industry",
            "parameters": {
                "type": "object",
                "properties": {
                    "client": {"type": "string", "description": "Company or client name"},
                    "issue": {"type": "string", "description": "Issue code like HCR, TAX, DEF"},
                    "year": {"type": "integer", "description": "Filing year"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_member_info",
            "description": "Get information about a member of Congress",
            "parameters": {
                "type": "object",
                "properties": {
                    "bioguide_id": {"type": "string", "description": "Bioguide ID of the member"}
                },
                "required": ["bioguide_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_member_votes",
            "description": "Get voting record for a member of Congress",
            "parameters": {
                "type": "object",
                "properties": {
                    "bioguide_id": {"type": "string", "description": "Bioguide ID of the member"},
                    "limit": {"type": "integer", "description": "Number of votes to return"}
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
                    "query": {"type": "string", "description": "Search term for bills"},
                    "congress": {"type": "integer", "description": "Congress number (default 118)"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_donors_by_employer",
            "description": "Find political donations from employees of a specific company",
            "parameters": {
                "type": "object",
                "properties": {
                    "employer": {"type": "string", "description": "Company/employer name"}
                },
                "required": ["employer"]
            }
        }
    }
]


async def execute_tool(name: str, args: Dict) -> Dict:
    """Execute a tool and return the result"""
    if name == "search_candidate":
        return await run_ballotbridge_command("candidate", "search", args["query"],
                                              state=args.get("state"), party=args.get("party"))

    elif name == "get_candidate_finances":
        return await run_ballotbridge_command("candidate", "totals", args["candidate_id"])

    elif name == "get_top_donors":
        return await run_ballotbridge_command("contributions", args["candidate_id"],
                                              limit=args.get("limit", 10))

    elif name == "get_pac_contributions":
        return await run_ballotbridge_command("pac", args["candidate_id"],
                                              limit=args.get("limit", 10))

    elif name == "search_lobbying":
        if args.get("client"):
            return await run_ballotbridge_command("lobbying", "client", args["client"])
        elif args.get("issue"):
            return await run_ballotbridge_command("lobbying", "issue", args["issue"])
        else:
            return await run_ballotbridge_command("lobbying", "search",
                                                  year=args.get("year"))

    elif name == "get_member_info":
        return await run_ballotbridge_command("member", "info", args["bioguide_id"])

    elif name == "get_member_votes":
        return await run_ballotbridge_command("member", "votes", args["bioguide_id"],
                                              limit=args.get("limit", 10))

    elif name == "search_bills":
        return await run_ballotbridge_command("bill", "search", args["query"],
                                              congress=args.get("congress", 118))

    elif name == "get_donors_by_employer":
        return await run_ballotbridge_command("donors", employer=args["employer"])

    return {"error": f"Unknown tool: {name}"}


def build_system_prompt(user_profile: Dict, language: str = "en") -> str:
    """Build a personalized system prompt for the AI agent"""
    lang_instructions = {
        "en": "Respond in English.",
        "es": "Responde en espanol.",
        "zh": "用中文回答。",
        "vi": "Tra loi bang tieng Viet.",
        "ko": "한국어로 답변하세요.",
        "ar": "أجب بالعربية.",
        "fr": "Repondez en francais.",
        "hi": "हिंदी में जवाब दें।",
        "pt": "Responda em portugues.",
        "tl": "Sumagot sa Tagalog."
    }

    base = f"""You are BallotBridge, a civic engagement assistant that helps people understand American politics.

{lang_instructions.get(language, lang_instructions["en"])}

Your capabilities:
- Search for any politician and show their campaign finances
- Show who funds politicians (individual donors and PACs)
- Search lobbying records by company
- Look up voting records for members of Congress
- Search for legislation and bills
- Educate users about campaign finance, lobbying, and how government works

User Profile:
- Name: {user_profile.get('name', 'Friend')}
- State: {user_profile.get('state', 'Unknown')}
- Interests: {', '.join(user_profile.get('policy_interests', [])) or 'Not specified'}

Guidelines:
1. Be factual and non-partisan - present data without political bias
2. Explain complex political concepts in simple terms
3. When showing financial data, highlight potential conflicts of interest
4. Encourage civic participation
5. If you don't have data, say so honestly
6. Format currency nicely (e.g., $1,234,567)
7. Keep responses concise for Telegram (under 4000 chars)

When users ask about politicians, always try to show:
- Basic info (party, office, state)
- Total fundraising and spending
- Top donors if relevant
- Any notable PAC contributions"""

    return base


async def process_query(
    user_message: str,
    user_profile: Dict,
    language: str = "en",
    max_iterations: int = 5
) -> str:
    """Process a user query using the OpenClaw agent pattern with tool use"""

    if not client:
        return "AI features are not available. Please set OPENAI_API_KEY."

    system_prompt = build_system_prompt(user_profile, language)

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message}
    ]

    for iteration in range(max_iterations):
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=2000
        )

        assistant_message = response.choices[0].message
        messages.append(assistant_message)

        if assistant_message.tool_calls:
            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                result = await execute_tool(tool_name, tool_args)

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result, default=str)
                })
        else:
            return assistant_message.content or "I couldn't generate a response."

    return "I ran into complexity processing this request. Please try a simpler question."


async def quick_candidate_lookup(query: str) -> Optional[Dict]:
    """Quick candidate search without AI - for button-based lookups"""
    result = await run_ballotbridge_command("candidate", "search", query, limit=5)
    return result


async def quick_candidate_totals(candidate_id: str) -> Optional[Dict]:
    """Quick candidate totals without AI"""
    result = await run_ballotbridge_command("candidate", "totals", candidate_id)
    return result


async def quick_contributions(candidate_id: str, limit: int = 10) -> Optional[Dict]:
    """Quick contributions lookup without AI"""
    result = await run_ballotbridge_command("contributions", candidate_id, limit=limit)
    return result


async def quick_pac_contributions(candidate_id: str, limit: int = 10) -> Optional[Dict]:
    """Quick PAC contributions without AI"""
    result = await run_ballotbridge_command("pac", candidate_id, limit=limit)
    return result


async def quick_lobbying_search(client_name: str) -> Optional[Dict]:
    """Quick lobbying search without AI"""
    result = await run_ballotbridge_command("lobbying", "client", client_name)
    return result
