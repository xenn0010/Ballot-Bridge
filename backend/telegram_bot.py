"""
BallotBridge Telegram Bot
Autonomous political education and civic engagement assistant
"""

import os
import logging
from datetime import datetime
from typing import Optional, Dict, List

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from api_clients import FECClient, SenateLDAClient
from database import init_db, SessionLocal, UserQuery, UserProfile
from openclaw_backend import handle_query as openclaw_handle_query

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable required")

POLICY_TOPICS = [
    "Healthcare", "Economy & Jobs", "Climate & Environment", "Education",
    "Immigration", "Criminal Justice", "Gun Policy", "Taxes",
    "Foreign Policy", "Civil Rights", "Housing", "Technology & Privacy"
]

LANGUAGES = [
    ("en", "English", "English"),
    ("es", "Espanol", "Spanish"),
    ("zh", "Chinese", "Chinese"),
    ("vi", "Tieng Viet", "Vietnamese"),
    ("tl", "Tagalog", "Tagalog"),
    ("ko", "Korean", "Korean"),
    ("ar", "Arabic", "Arabic"),
    ("fr", "Francais", "French"),
    ("hi", "Hindi", "Hindi"),
    ("pt", "Portugues", "Portuguese")
]

TRANSLATIONS = {
    "en": {
        "welcome": "Hey {name}! I'm BallotBridge, your guide to understanding American politics.\n\nI help you:\n- See who funds any politician\n- Understand how money shapes policy\n- Track issues you care about\n- Learn how government works",
        "welcome_back": "Welcome back, {name}! What would you like to do?",
        "get_started": "Get Started",
        "choose_language": "First, choose your language:",
        "choose_state": "What state do you live in?",
        "choose_interests": "Select the issues you care about (tap multiple, then Done):",
        "done_selecting": "Done Selecting",
        "all_set": "You're all set!",
        "focus_on": "I'll focus on:",
        "what_to_do": "What would you like to do?",
        "search_politician": "Search a Politician",
        "who_funds_rep": "Who Funds My Rep?",
        "learn_money": "Learn About Money in Politics",
        "search_lobbying": "Search Lobbying",
        "update_interests": "Update My Interests",
        "change_language": "Change Language",
        "back_menu": "Back to Menu",
        "loading": "Loading...",
        "no_data": "No data found",
        "total_raised": "Total Raised",
        "total_spent": "Total Spent",
        "cash_on_hand": "Cash on Hand",
        "individual_donations": "Individual Donations",
        "pac_money": "PAC Money",
        "see_donors": "See Top Donors",
        "see_pacs": "See PAC Money",
        "top_donors": "Top Donors:",
        "top_pacs": "Top PAC Contributors:",
        "select_politician": "Select a politician or search:",
        "search_by_name": "Search by Name...",
        "type_name": "Type the politician's name:",
        "reps_from": "Representatives from {state}:",
        "campaign_finance_title": "Campaign Finance 101",
        "how_bill_title": "How a Bill Becomes Law",
        "lobbying_title": "What is Lobbying?",
        "pacs_title": "PACs vs Super PACs",
        "what_learn": "What would you like to learn about?"
    },
    "es": {
        "welcome": "Hola {name}! Soy BallotBridge, tu guia para entender la politica estadounidense.\n\nTe ayudo a:\n- Ver quien financia a los politicos\n- Entender como el dinero influye en la politica\n- Seguir los temas que te importan\n- Aprender como funciona el gobierno",
        "welcome_back": "Bienvenido de nuevo, {name}! Que te gustaria hacer?",
        "get_started": "Comenzar",
        "choose_language": "Primero, elige tu idioma:",
        "choose_state": "En que estado vives?",
        "choose_interests": "Selecciona los temas que te importan (toca varios, luego Listo):",
        "done_selecting": "Listo",
        "all_set": "Todo listo!",
        "focus_on": "Me enfocare en:",
        "what_to_do": "Que te gustaria hacer?",
        "search_politician": "Buscar un Politico",
        "who_funds_rep": "Quien Financia a Mi Representante?",
        "learn_money": "Aprender Sobre Dinero en Politica",
        "search_lobbying": "Buscar Cabildeo",
        "update_interests": "Actualizar Mis Intereses",
        "change_language": "Cambiar Idioma",
        "back_menu": "Volver al Menu",
        "loading": "Cargando...",
        "no_data": "No se encontraron datos",
        "total_raised": "Total Recaudado",
        "total_spent": "Total Gastado",
        "cash_on_hand": "Efectivo Disponible",
        "individual_donations": "Donaciones Individuales",
        "pac_money": "Dinero de PAC",
        "see_donors": "Ver Principales Donantes",
        "see_pacs": "Ver Dinero de PAC",
        "top_donors": "Principales Donantes:",
        "top_pacs": "Principales Contribuyentes PAC:",
        "select_politician": "Selecciona un politico o busca:",
        "search_by_name": "Buscar por Nombre...",
        "type_name": "Escribe el nombre del politico:",
        "reps_from": "Representantes de {state}:",
        "campaign_finance_title": "Financiamiento de Campanas 101",
        "how_bill_title": "Como un Proyecto se Convierte en Ley",
        "lobbying_title": "Que es el Cabildeo?",
        "pacs_title": "PACs vs Super PACs",
        "what_learn": "Que te gustaria aprender?"
    },
    "zh": {
        "welcome": "你好 {name}! 我是BallotBridge，帮助你了解美国政治。\n\n我可以帮你：\n- 查看谁资助政客\n- 了解金钱如何影响政策\n- 跟踪你关心的议题\n- 学习政府如何运作",
        "welcome_back": "欢迎回来，{name}! 你想做什么？",
        "get_started": "开始",
        "choose_language": "首先，选择你的语言：",
        "choose_state": "你住在哪个州？",
        "choose_interests": "选择你关心的议题（点击多个，然后完成）：",
        "done_selecting": "完成选择",
        "all_set": "一切就绪！",
        "focus_on": "我会关注：",
        "what_to_do": "你想做什么？",
        "search_politician": "搜索政客",
        "who_funds_rep": "谁资助我的代表？",
        "learn_money": "了解政治中的金钱",
        "search_lobbying": "搜索游说",
        "update_interests": "更新我的兴趣",
        "change_language": "更改语言",
        "back_menu": "返回菜单",
        "loading": "加载中...",
        "no_data": "未找到数据",
        "total_raised": "总筹款",
        "total_spent": "总支出",
        "cash_on_hand": "手头现金",
        "individual_donations": "个人捐款",
        "pac_money": "PAC资金",
        "see_donors": "查看主要捐赠者",
        "see_pacs": "查看PAC资金",
        "top_donors": "主要捐赠者：",
        "top_pacs": "主要PAC贡献者：",
        "select_politician": "选择政客或搜索：",
        "search_by_name": "按名称搜索...",
        "type_name": "输入政客姓名：",
        "reps_from": "{state}的代表：",
        "campaign_finance_title": "竞选资金101",
        "how_bill_title": "法案如何成为法律",
        "lobbying_title": "什么是游说？",
        "pacs_title": "PAC与超级PAC",
        "what_learn": "你想学习什么？"
    },
    "vi": {
        "welcome": "Xin chao {name}! Toi la BallotBridge, huong dan ban hieu chinh tri My.\n\nToi giup ban:\n- Xem ai tai tro cho chinh tri gia\n- Hieu cach tien anh huong chinh sach\n- Theo doi cac van de ban quan tam\n- Tim hieu cach chinh phu hoat dong",
        "welcome_back": "Chao mung tro lai, {name}! Ban muon lam gi?",
        "get_started": "Bat Dau",
        "choose_language": "Truoc tien, chon ngon ngu cua ban:",
        "choose_state": "Ban song o tieu bang nao?",
        "choose_interests": "Chon cac van de ban quan tam (cham nhieu, sau do Xong):",
        "done_selecting": "Xong",
        "all_set": "Tat ca da san sang!",
        "focus_on": "Toi se tap trung vao:",
        "what_to_do": "Ban muon lam gi?",
        "search_politician": "Tim Chinh Tri Gia",
        "who_funds_rep": "Ai Tai Tro Dai Dien Cua Toi?",
        "learn_money": "Tim Hieu Ve Tien Trong Chinh Tri",
        "search_lobbying": "Tim Van Dong Hanh Lang",
        "update_interests": "Cap Nhat So Thich",
        "change_language": "Doi Ngon Ngu",
        "back_menu": "Quay Lai Menu",
        "loading": "Dang tai...",
        "no_data": "Khong tim thay du lieu",
        "total_raised": "Tong So Quyen Gop",
        "total_spent": "Tong Chi Tieu",
        "cash_on_hand": "Tien Mat",
        "individual_donations": "Dong Gop Ca Nhan",
        "pac_money": "Tien PAC",
        "see_donors": "Xem Nha Tai Tro Hang Dau",
        "see_pacs": "Xem Tien PAC",
        "top_donors": "Nha Tai Tro Hang Dau:",
        "top_pacs": "Dong Gop PAC Hang Dau:",
        "select_politician": "Chon chinh tri gia hoac tim kiem:",
        "search_by_name": "Tim theo Ten...",
        "type_name": "Nhap ten chinh tri gia:",
        "reps_from": "Dai dien tu {state}:",
        "campaign_finance_title": "Tai Chinh Chien Dich 101",
        "how_bill_title": "Du Luat Thanh Luat Nhu The Nao",
        "lobbying_title": "Van Dong Hanh Lang La Gi?",
        "pacs_title": "PAC vs Super PAC",
        "what_learn": "Ban muon tim hieu gi?"
    }
}

def get_text(lang: str, key: str, **kwargs) -> str:
    """Get translated text for a key"""
    translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    text = translations.get(key, TRANSLATIONS["en"].get(key, key))
    if kwargs:
        text = text.format(**kwargs)
    return text

def get_or_create_profile(user_id: str) -> UserProfile:
    """Get or create user profile"""
    db = SessionLocal()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
        if not profile:
            profile = UserProfile(
                user_id=user_id,
                platform="telegram",
                policy_interests=[],
                top_issues=[],
                education_topics_completed=[],
                quiz_scores={},
                representatives_contacted=[],
                candidates_followed=[],
                bills_tracked=[],
                conversation_history=[]
            )
            db.add(profile)
            db.commit()
            db.refresh(profile)
        return profile
    finally:
        db.close()


def update_profile(user_id: str, **kwargs) -> UserProfile:
    """Update user profile fields"""
    db = SessionLocal()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
        if profile:
            for key, value in kwargs.items():
                if hasattr(profile, key):
                    setattr(profile, key, value)
            profile.last_interaction = datetime.utcnow()
            db.commit()
            db.refresh(profile)
        return profile
    finally:
        db.close()


def get_profile_dict(user_id: str) -> Dict:
    """Get profile as dictionary for AI context"""
    profile = get_or_create_profile(user_id)
    return {
        "name": profile.name,
        "language": profile.language or "en",
        "state": profile.state,
        "zip_code": profile.zip_code,
        "district": profile.congressional_district,
        "policy_interests": profile.policy_interests or [],
        "top_issues": profile.top_issues or [],
        "onboarding_complete": profile.onboarding_complete,
        "topics_learned": profile.education_topics_completed or [],
        "candidates_following": profile.candidates_followed or []
    }


def log_query(user_id: str, query_type: str, query_text: str, query_params: dict = None):
    """Log user query to database"""
    db = SessionLocal()
    try:
        db.add(UserQuery(
            user_id=str(user_id),
            platform="telegram",
            query_type=query_type,
            query_text=query_text,
            query_params=query_params or {}
        ))
        db.commit()
    finally:
        db.close()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send welcome message and begin onboarding with buttons"""
    user_id = str(update.effective_user.id)
    profile = get_or_create_profile(user_id)
    lang = profile.language or "en"

    if profile.onboarding_complete and profile.name:
        keyboard = [
            [InlineKeyboardButton(get_text(lang, "search_politician"), callback_data="action_search_politician")],
            [InlineKeyboardButton(get_text(lang, "who_funds_rep"), callback_data="action_my_rep_funding")],
            [InlineKeyboardButton(get_text(lang, "learn_money"), callback_data="action_learn")],
            [InlineKeyboardButton(get_text(lang, "search_lobbying"), callback_data="action_lobbying")],
            [InlineKeyboardButton(get_text(lang, "update_interests"), callback_data="action_interests")],
            [InlineKeyboardButton(get_text(lang, "change_language"), callback_data="action_language")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        welcome = get_text(lang, "welcome_back", name=profile.name)
        await update.message.reply_text(welcome, reply_markup=reply_markup)
    else:
        user_first_name = update.effective_user.first_name or "there"
        keyboard = [
            [InlineKeyboardButton("Get Started / Comenzar / 开始", callback_data="onboard_start")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        welcome = f"""Hey {user_first_name}! I'm BallotBridge, your guide to understanding American politics.

I help you:
- See who funds any politician
- Understand how money shapes policy
- Track issues you care about
- Learn how government works

Hablo espanol. 我说中文. Toi noi tieng Viet."""
        await update.message.reply_text(welcome, reply_markup=reply_markup)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show help"""
    help_text = """I'm here to help you understand politics!

Just ask me anything like:
- "Who funds Bernie Sanders?"
- "Show me Amazon's lobbying"
- "How does a bill become law?"
- "What's a Super PAC?"
- "Who are my representatives?"

QUICK COMMANDS:
/start - Restart our conversation
/profile - See what I know about you
/interests - Update your policy interests
/learn - Get a quick civics lesson

Or just chat with me naturally - I understand plain English!"""
    await update.message.reply_text(help_text)


async def show_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show user's saved profile"""
    user_id = str(update.effective_user.id)
    profile = get_profile_dict(user_id)

    response = "Here's what I know about you:\n\n"

    if profile.get("name"):
        response += f"Name: {profile['name']}\n"
    if profile.get("state"):
        response += f"State: {profile['state']}\n"
    if profile.get("policy_interests"):
        response += f"Interests: {', '.join(profile['policy_interests'])}\n"
    if profile.get("top_issues"):
        response += f"Top Issues: {', '.join(profile['top_issues'])}\n"
    if profile.get("candidates_following"):
        response += f"Following: {len(profile['candidates_following'])} candidates\n"

    if not any([profile.get("name"), profile.get("state"), profile.get("policy_interests")]):
        response = "I don't know much about you yet! Chat with me and I'll learn your interests."

    response += "\nUse /interests to update your policy interests."
    await update.message.reply_text(response)


async def update_interests(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Let user update their interests"""
    keyboard = []
    for i in range(0, len(POLICY_TOPICS), 2):
        row = []
        row.append(InlineKeyboardButton(POLICY_TOPICS[i], callback_data=f"interest_{POLICY_TOPICS[i]}"))
        if i + 1 < len(POLICY_TOPICS):
            row.append(InlineKeyboardButton(POLICY_TOPICS[i+1], callback_data=f"interest_{POLICY_TOPICS[i+1]}"))
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton("Done", callback_data="interest_done")])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Select the policy areas you care about most (tap multiple):",
        reply_markup=reply_markup
    )


US_STATES = [
    ("AL", "Alabama"), ("AK", "Alaska"), ("AZ", "Arizona"), ("AR", "Arkansas"),
    ("CA", "California"), ("CO", "Colorado"), ("CT", "Connecticut"), ("DE", "Delaware"),
    ("FL", "Florida"), ("GA", "Georgia"), ("HI", "Hawaii"), ("ID", "Idaho"),
    ("IL", "Illinois"), ("IN", "Indiana"), ("IA", "Iowa"), ("KS", "Kansas"),
    ("KY", "Kentucky"), ("LA", "Louisiana"), ("ME", "Maine"), ("MD", "Maryland"),
    ("MA", "Massachusetts"), ("MI", "Michigan"), ("MN", "Minnesota"), ("MS", "Mississippi"),
    ("MO", "Missouri"), ("MT", "Montana"), ("NE", "Nebraska"), ("NV", "Nevada"),
    ("NH", "New Hampshire"), ("NJ", "New Jersey"), ("NM", "New Mexico"), ("NY", "New York"),
    ("NC", "North Carolina"), ("ND", "North Dakota"), ("OH", "Ohio"), ("OK", "Oklahoma"),
    ("OR", "Oregon"), ("PA", "Pennsylvania"), ("RI", "Rhode Island"), ("SC", "South Carolina"),
    ("SD", "South Dakota"), ("TN", "Tennessee"), ("TX", "Texas"), ("UT", "Utah"),
    ("VT", "Vermont"), ("VA", "Virginia"), ("WA", "Washington"), ("WV", "West Virginia"),
    ("WI", "Wisconsin"), ("WY", "Wyoming"), ("DC", "Washington DC")
]

POPULAR_POLITICIANS = [
    ("Bernie Sanders", "P60007168"),
    ("Alexandria Ocasio-Cortez", "H8NY15148"),
    ("Donald Trump", "P80001571"),
    ("Joe Biden", "P80000722"),
    ("Nancy Pelosi", "H6CA05245"),
    ("Ted Cruz", "S4TX00107"),
    ("Elizabeth Warren", "S2MA00170"),
    ("Marco Rubio", "S0FL00338")
]


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle button callbacks"""
    query = update.callback_query
    await query.answer()

    user_id = str(update.effective_user.id)
    data = query.data

    # Get user's language
    profile = get_or_create_profile(user_id)
    lang = profile.language or "en"

    # Onboarding flow
    if data == "onboard_start":
        keyboard = []
        for code, native, english in LANGUAGES:
            keyboard.append([InlineKeyboardButton(f"{native} ({english})", callback_data=f"lang_{code}")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Choose your language / Elige tu idioma / 选择语言:", reply_markup=reply_markup)

    elif data.startswith("lang_"):
        selected_lang = data.replace("lang_", "")
        update_profile(user_id, language=selected_lang)
        lang = selected_lang
        keyboard = []
        for i in range(0, len(US_STATES), 4):
            row = [InlineKeyboardButton(s[0], callback_data=f"state_{s[0]}") for s in US_STATES[i:i+4]]
            keyboard.append(row)
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(get_text(lang, "choose_state"), reply_markup=reply_markup)

    elif data == "action_language":
        keyboard = []
        for code, native, english in LANGUAGES:
            keyboard.append([InlineKeyboardButton(f"{native} ({english})", callback_data=f"setlang_{code}")])
        keyboard.append([InlineKeyboardButton(get_text(lang, "back_menu"), callback_data="back_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(get_text(lang, "choose_language"), reply_markup=reply_markup)

    elif data.startswith("setlang_"):
        new_lang = data.replace("setlang_", "")
        update_profile(user_id, language=new_lang)
        lang = new_lang
        keyboard = [
            [InlineKeyboardButton(get_text(lang, "search_politician"), callback_data="action_search_politician")],
            [InlineKeyboardButton(get_text(lang, "who_funds_rep"), callback_data="action_my_rep_funding")],
            [InlineKeyboardButton(get_text(lang, "learn_money"), callback_data="action_learn")],
            [InlineKeyboardButton(get_text(lang, "search_lobbying"), callback_data="action_lobbying")],
            [InlineKeyboardButton(get_text(lang, "update_interests"), callback_data="action_interests")],
            [InlineKeyboardButton(get_text(lang, "change_language"), callback_data="action_language")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(get_text(lang, "what_to_do"), reply_markup=reply_markup)

    elif data.startswith("state_"):
        state = data.replace("state_", "")
        update_profile(user_id, state=state)
        keyboard = []
        for i in range(0, len(POLICY_TOPICS), 2):
            row = [InlineKeyboardButton(t, callback_data=f"topic_{t}") for t in POLICY_TOPICS[i:i+2]]
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("Done Selecting", callback_data="topics_done")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            f"Got it, you're in {state}!\n\nNow select the issues you care about (tap multiple, then Done):",
            reply_markup=reply_markup
        )

    elif data.startswith("topic_"):
        topic = data.replace("topic_", "")
        profile = get_or_create_profile(user_id)
        interests = profile.policy_interests or []
        if topic in interests:
            interests.remove(topic)
        else:
            interests.append(topic)
        update_profile(user_id, policy_interests=interests)

        keyboard = []
        for i in range(0, len(POLICY_TOPICS), 2):
            row = []
            for t in POLICY_TOPICS[i:i+2]:
                check = "[X] " if t in interests else ""
                row.append(InlineKeyboardButton(f"{check}{t}", callback_data=f"topic_{t}"))
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("Done Selecting", callback_data="topics_done")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            f"Selected: {', '.join(interests) if interests else 'None yet'}\n\nTap to toggle, then Done:",
            reply_markup=reply_markup
        )

    elif data == "topics_done":
        profile_dict = get_profile_dict(user_id)
        interests = profile_dict.get("policy_interests", [])
        update_profile(user_id, onboarding_complete=True)

        keyboard = [
            [InlineKeyboardButton(get_text(lang, "search_politician"), callback_data="action_search_politician")],
            [InlineKeyboardButton(get_text(lang, "who_funds_rep"), callback_data="action_my_rep_funding")],
            [InlineKeyboardButton(get_text(lang, "learn_money"), callback_data="action_learn")],
            [InlineKeyboardButton(get_text(lang, "search_lobbying"), callback_data="action_lobbying")],
            [InlineKeyboardButton(get_text(lang, "change_language"), callback_data="action_language")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        msg = get_text(lang, "all_set")
        if interests:
            msg += f"\n\n{get_text(lang, 'focus_on')} {', '.join(interests)}"
        msg += f"\n\n{get_text(lang, 'what_to_do')}"
        await query.edit_message_text(msg, reply_markup=reply_markup)

    # Main actions
    elif data == "action_search_politician":
        keyboard = []
        for name, pid in POPULAR_POLITICIANS:
            keyboard.append([InlineKeyboardButton(name, callback_data=f"politician_{pid}")])
        keyboard.append([InlineKeyboardButton(get_text(lang, "search_by_name"), callback_data="politician_search")])
        keyboard.append([InlineKeyboardButton(get_text(lang, "back_menu"), callback_data="back_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(get_text(lang, "select_politician"), reply_markup=reply_markup)

    elif data.startswith("politician_"):
        candidate_id = data.replace("politician_", "")
        if candidate_id == "search":
            context.user_data["awaiting"] = "politician_name"
            await query.edit_message_text(get_text(lang, "type_name"))
        else:
            await query.edit_message_text(get_text(lang, "loading"))
            fec = FECClient()
            result = await fec.get_candidate_totals(candidate_id, 2024)
            if result:
                def fmt(n):
                    return f"${n:,.0f}" if n else "$0"
                keyboard = [
                    [InlineKeyboardButton(get_text(lang, "see_donors"), callback_data=f"donors_{candidate_id}")],
                    [InlineKeyboardButton(get_text(lang, "see_pacs"), callback_data=f"pacs_{candidate_id}")],
                    [InlineKeyboardButton(get_text(lang, "back_menu"), callback_data="back_menu")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                msg = f"""**{result['name']}** ({result['party']})

{get_text(lang, "total_raised")}: {fmt(result['receipts'])}
{get_text(lang, "total_spent")}: {fmt(result['disbursements'])}
{get_text(lang, "cash_on_hand")}: {fmt(result['cash_on_hand'])}

{get_text(lang, "individual_donations")}: {fmt(result['individual_contributions'])}
{get_text(lang, "pac_money")}: {fmt(result['pac_contributions'])}"""
                await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=reply_markup)
            else:
                await query.edit_message_text(get_text(lang, "no_data"))

    elif data.startswith("donors_"):
        candidate_id = data.replace("donors_", "")
        fec = FECClient()
        result = await fec.get_contributions(candidate_id, limit=10)
        keyboard = [[InlineKeyboardButton("Back", callback_data=f"politician_{candidate_id}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        if result["results"]:
            msg = f"Top Donors:\n\n"
            for c in result["results"][:10]:
                amount = c.get('amount') or 0
                name = c.get('contributor_name') or 'Unknown'
                employer = c.get('employer') or ''
                msg += f"- {name}: ${amount:,.0f}"
                if employer:
                    msg += f" ({employer})"
                msg += "\n"
            await query.edit_message_text(msg, reply_markup=reply_markup)
        else:
            await query.edit_message_text("No donor data found.", reply_markup=reply_markup)

    elif data.startswith("pacs_"):
        candidate_id = data.replace("pacs_", "")
        fec = FECClient()
        result = await fec.get_pac_contributions(candidate_id, limit=10)
        keyboard = [[InlineKeyboardButton("Back", callback_data=f"politician_{candidate_id}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        if result["results"]:
            msg = f"Top PAC Contributors:\n\n"
            for c in result["results"][:10]:
                amount = c.get('amount') or 0
                name = c.get('committee_name') or 'Unknown'
                msg += f"- {name}: ${amount:,.0f}\n"
            await query.edit_message_text(msg, reply_markup=reply_markup)
        else:
            await query.edit_message_text("No PAC data found.", reply_markup=reply_markup)

    elif data == "action_my_rep_funding":
        profile = get_profile_dict(user_id)
        if not profile.get("state"):
            keyboard = []
            for i in range(0, len(US_STATES), 4):
                row = [InlineKeyboardButton(s[0], callback_data=f"myrep_state_{s[0]}") for s in US_STATES[i:i+4]]
                keyboard.append(row)
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text("First, select your state:", reply_markup=reply_markup)
        else:
            await show_state_reps(query, profile["state"])

    elif data.startswith("myrep_state_"):
        state = data.replace("myrep_state_", "")
        update_profile(user_id, state=state)
        await show_state_reps(query, state)

    elif data == "action_learn":
        keyboard = [
            [InlineKeyboardButton("Campaign Finance 101", callback_data="learn_finance")],
            [InlineKeyboardButton("How a Bill Becomes Law", callback_data="learn_bill")],
            [InlineKeyboardButton("What is Lobbying?", callback_data="learn_lobbying")],
            [InlineKeyboardButton("PACs vs Super PACs", callback_data="learn_pacs")],
            [InlineKeyboardButton("Back to Menu", callback_data="back_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("What would you like to learn about?", reply_markup=reply_markup)

    elif data == "learn_finance":
        keyboard = [[InlineKeyboardButton("Back", callback_data="action_learn")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        msg = """**Campaign Finance 101**

How politicians raise money:

- Individual Limit: $3,300 per election
- PACs: $5,000 per election
- Super PACs: Unlimited (but no coordination)
- Dark Money: Undisclosed sources

Why it matters: Follow the money to see potential conflicts of interest. Who funds a politician often predicts how they'll vote."""
        await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=reply_markup)

    elif data == "learn_bill":
        keyboard = [[InlineKeyboardButton("Back", callback_data="action_learn")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        msg = """**How a Bill Becomes Law**

1. Introduction - A member introduces it
2. Committee - Study and markup
3. Floor Vote - Full chamber votes
4. Other Chamber - Repeats process
5. Conference - Reconcile differences
6. President - Signs or vetoes

Reality: Only ~4% of bills become law!"""
        await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=reply_markup)

    elif data == "learn_lobbying":
        keyboard = [[InlineKeyboardButton("Back", callback_data="action_learn")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        msg = """**What is Lobbying?**

Lobbying = trying to influence government

Who lobbies:
- Corporations (biggest spenders)
- Trade associations
- Unions
- Advocacy groups

The money: Over $4 BILLION/year spent on lobbying Congress."""
        await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=reply_markup)

    elif data == "learn_pacs":
        keyboard = [[InlineKeyboardButton("Back", callback_data="action_learn")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        msg = """**PACs vs Super PACs**

PAC (Political Action Committee):
- Max $5,000 to candidates
- Can coordinate with campaigns
- Donors disclosed

Super PAC:
- UNLIMITED money
- Cannot coordinate with campaigns
- Often funded by billionaires

Dark Money Groups:
- Don't disclose donors
- Often run "issue ads\""""
        await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=reply_markup)

    elif data == "action_lobbying":
        keyboard = [
            [InlineKeyboardButton("Amazon", callback_data="lobby_Amazon")],
            [InlineKeyboardButton("Google", callback_data="lobby_Google")],
            [InlineKeyboardButton("Facebook/Meta", callback_data="lobby_Meta")],
            [InlineKeyboardButton("Pharmaceutical Industry", callback_data="lobby_Pharmaceutical")],
            [InlineKeyboardButton("Oil & Gas", callback_data="lobby_Oil")],
            [InlineKeyboardButton("Search Other...", callback_data="lobby_search")],
            [InlineKeyboardButton("Back to Menu", callback_data="back_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Search lobbying by company:", reply_markup=reply_markup)

    elif data.startswith("lobby_"):
        company = data.replace("lobby_", "")
        if company == "search":
            context.user_data["awaiting"] = "lobbying_search"
            await query.edit_message_text("Type a company or industry name:")
        else:
            await query.edit_message_text(f"Searching lobbying for {company}...")
            lda = SenateLDAClient()
            result = await lda.search_filings(client_name=company, limit=5)
            keyboard = [[InlineKeyboardButton("Back", callback_data="action_lobbying")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            if result["results"]:
                msg = f"Lobbying by {company}:\n\n"
                for f in result["results"]:
                    msg += f"- {f['client_name']} ({f['filing_year']})\n"
                    if f.get('registrant_name'):
                        msg += f"  Firm: {f['registrant_name']}\n"
                    if f.get('issues'):
                        msg += f"  Issues: {', '.join(f['issues'][:3])}\n"
                msg += f"\nTotal filings: {result['count']:,}"
                await query.edit_message_text(msg, reply_markup=reply_markup)
            else:
                await query.edit_message_text(f"No lobbying found for {company}", reply_markup=reply_markup)

    elif data == "action_interests":
        keyboard = []
        profile = get_or_create_profile(user_id)
        interests = profile.policy_interests or []
        for i in range(0, len(POLICY_TOPICS), 2):
            row = []
            for t in POLICY_TOPICS[i:i+2]:
                check = "[X] " if t in interests else ""
                row.append(InlineKeyboardButton(f"{check}{t}", callback_data=f"interest_{t}"))
            keyboard.append(row)
        keyboard.append([InlineKeyboardButton("Done", callback_data="interest_done")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Update your interests (tap to toggle):", reply_markup=reply_markup)

    elif data.startswith("interest_"):
        topic = data.replace("interest_", "")

        if topic == "done":
            profile = get_profile_dict(user_id)
            interests = profile.get("policy_interests", [])
            keyboard = [
                [InlineKeyboardButton("Back to Menu", callback_data="back_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            if interests:
                await query.edit_message_text(
                    f"Your interests: {', '.join(interests)}",
                    reply_markup=reply_markup
                )
            else:
                await query.edit_message_text("No interests selected.", reply_markup=reply_markup)
        else:
            profile = get_or_create_profile(user_id)
            interests = profile.policy_interests or []
            if topic in interests:
                interests.remove(topic)
            else:
                interests.append(topic)
            update_profile(user_id, policy_interests=interests)

            keyboard = []
            for i in range(0, len(POLICY_TOPICS), 2):
                row = []
                for t in POLICY_TOPICS[i:i+2]:
                    check = "[X] " if t in interests else ""
                    row.append(InlineKeyboardButton(f"{check}{t}", callback_data=f"interest_{t}"))
                keyboard.append(row)
            keyboard.append([InlineKeyboardButton("Done", callback_data="interest_done")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(
                f"Selected: {', '.join(interests) if interests else 'None'}",
                reply_markup=reply_markup
            )

    elif data == "back_menu":
        keyboard = [
            [InlineKeyboardButton(get_text(lang, "search_politician"), callback_data="action_search_politician")],
            [InlineKeyboardButton(get_text(lang, "who_funds_rep"), callback_data="action_my_rep_funding")],
            [InlineKeyboardButton(get_text(lang, "learn_money"), callback_data="action_learn")],
            [InlineKeyboardButton(get_text(lang, "search_lobbying"), callback_data="action_lobbying")],
            [InlineKeyboardButton(get_text(lang, "update_interests"), callback_data="action_interests")],
            [InlineKeyboardButton(get_text(lang, "change_language"), callback_data="action_language")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(get_text(lang, "what_to_do"), reply_markup=reply_markup)


async def show_state_reps(query, state: str):
    """Show representatives for a state with funding links"""
    await query.edit_message_text(f"Loading representatives from {state}...")

    fec = FECClient()
    try:
        result = await fec.search_candidates_by_state(state, limit=10)
        keyboard = []
        if result.get("results"):
            for c in result["results"][:8]:
                name = c['name']
                party = c.get('party', '?')
                keyboard.append([InlineKeyboardButton(
                    f"{name} ({party})",
                    callback_data=f"politician_{c['candidate_id']}"
                )])
        keyboard.append([InlineKeyboardButton("Back to Menu", callback_data="back_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)

        if result.get("results"):
            await query.edit_message_text(f"Representatives from {state}:", reply_markup=reply_markup)
        else:
            await query.edit_message_text(f"No candidates found for {state}. Try searching by name.", reply_markup=reply_markup)
    except Exception as e:
        keyboard = [[InlineKeyboardButton("Back to Menu", callback_data="back_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"Error loading reps: {str(e)}", reply_markup=reply_markup)


async def learn_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Quick civics lesson"""
    lessons = [
        {
            "title": "How Campaign Finance Works",
            "content": """Campaign finance is how politicians raise money to run for office.

KEY CONCEPTS:
- Individual Contribution Limit: $3,300 per election to a candidate
- PACs: Political Action Committees can donate $5,000 per election
- Super PACs: Can raise unlimited money but can't coordinate with candidates
- Dark Money: Donations where the source isn't disclosed

WHY IT MATTERS:
Politicians often vote in ways that benefit their major donors. By following the money, you can see potential conflicts of interest.

Want me to look up a specific politician's funding?"""
        },
        {
            "title": "How a Bill Becomes Law",
            "content": """The path from idea to law:

1. INTRODUCTION: A member of Congress introduces the bill
2. COMMITTEE: It goes to a committee for study and markup
3. FLOOR VOTE: If it passes committee, the full chamber votes
4. OTHER CHAMBER: The process repeats in the other chamber
5. CONFERENCE: If versions differ, a conference committee reconciles
6. PRESIDENT: The President signs it or vetoes it

REALITY CHECK:
Only about 4% of bills introduced ever become law. Many are introduced just to please constituents or make a statement.

Want to search for bills on a topic you care about?"""
        },
        {
            "title": "What is Lobbying?",
            "content": """Lobbying is when people try to influence government decisions.

WHO LOBBIES:
- Corporations (the biggest spenders)
- Trade associations (groups of companies)
- Unions
- Non-profits and advocacy groups

HOW IT WORKS:
Lobbyists meet with legislators, testify at hearings, and provide information (their perspective) on issues.

THE MONEY:
Lobbying spending exceeds $4 billion per year. Companies often lobby on issues directly affecting their profits.

Want me to show you who's lobbying on a specific issue?"""
        }
    ]

    import random
    lesson = random.choice(lessons)
    await update.message.reply_text(f"**{lesson['title']}**\n\n{lesson['content']}", parse_mode="Markdown")


async def handle_ai_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle natural language queries using OpenClaw Backend"""
    user_id = str(update.effective_user.id)
    user_message = update.message.text.strip()

    profile = get_profile_dict(user_id)
    lang = profile.get("language", "en")

    await update.message.reply_text("Thinking...")

    try:
        response = await openclaw_handle_query(user_id, user_message)

        keyboard = [[InlineKeyboardButton(get_text(lang, "back_menu"), callback_data="back_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(response, reply_markup=reply_markup)

    except Exception as e:
        logger.error(f"OpenClaw query error: {e}")
        await update.message.reply_text(
            f"I ran into an issue: {str(e)}\n\nTry using the menu buttons instead.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Menu", callback_data="back_menu")]])
        )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle text messages - check for awaiting input first"""
    user_id = str(update.effective_user.id)
    text = update.message.text.strip()

    awaiting = context.user_data.get("awaiting")

    if awaiting == "politician_name":
        context.user_data["awaiting"] = None
        await update.message.reply_text(f"Searching for {text}...")
        fec = FECClient()
        result = await fec.search_candidates(text, limit=5)
        if result["results"]:
            keyboard = []
            for c in result["results"]:
                name = c['name']
                party = c.get('party', '?')
                state = c.get('state', '?')
                keyboard.append([InlineKeyboardButton(
                    f"{name} ({party}-{state})",
                    callback_data=f"politician_{c['candidate_id']}"
                )])
            keyboard.append([InlineKeyboardButton("Back to Menu", callback_data="back_menu")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text("Select a candidate:", reply_markup=reply_markup)
        else:
            keyboard = [[InlineKeyboardButton("Try Again", callback_data="action_search_politician")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(f"No candidates found for '{text}'", reply_markup=reply_markup)

    elif awaiting == "lobbying_search":
        context.user_data["awaiting"] = None
        await update.message.reply_text(f"Searching lobbying for {text}...")
        lda = SenateLDAClient()
        result = await lda.search_filings(client_name=text, limit=5)
        keyboard = [[InlineKeyboardButton("Back", callback_data="action_lobbying")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        if result["results"]:
            msg = f"Lobbying by '{text}':\n\n"
            for f in result["results"]:
                msg += f"- {f['client_name']} ({f['filing_year']})\n"
                if f.get('registrant_name'):
                    msg += f"  Firm: {f['registrant_name']}\n"
                if f.get('issues'):
                    msg += f"  Issues: {', '.join(f['issues'][:3])}\n"
            msg += f"\nTotal: {result['count']:,} filings"
            await update.message.reply_text(msg, reply_markup=reply_markup)
        else:
            await update.message.reply_text(f"No lobbying found for '{text}'", reply_markup=reply_markup)

    else:
        await handle_ai_query(update, context)


def main():
    """Start the bot"""
    init_db()

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("profile", show_profile))
    application.add_handler(CommandHandler("interests", update_interests))
    application.add_handler(CommandHandler("learn", learn_command))
    application.add_handler(CallbackQueryHandler(handle_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Starting BallotBridge Telegram bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
