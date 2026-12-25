"""
NLP Understanding service using OpenAI GPT-4 / Gemini.
Analyzes complaints, extracts form fields, generates responses.
"""

import os
import json
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

DEMO_MODE = os.environ.get("DEMO_MODE", "true").lower() == "true"

CATEGORIES = [
    "pension", "ration_card", "healthcare", "water_electricity",
    "property_tax", "govt_schemes", "public_grievance"
]

CATEGORY_FORM_FIELDS = {
    "pension": ["full_name", "age", "pension_number", "pension_type", "bank_name", "bank_account_number", "ifsc_code", "issue_description", "last_received_date"],
    "ration_card": ["family_head_name", "ration_card_number", "card_type", "ration_shop_number", "num_family_members", "address", "issue_description"],
    "healthcare": ["patient_name", "age", "gender", "health_card_number", "hospital_name", "condition_description", "treatment_required", "urgency_level"],
    "water_electricity": ["consumer_number", "connection_type", "address", "locality", "issue_type", "issue_description", "duration_of_problem"],
    "property_tax": ["property_id", "owner_name", "property_address", "property_type", "tax_assessment_number", "issue_description", "last_payment_date"],
    "govt_schemes": ["applicant_name", "age", "aadhar_number", "scheme_name", "current_status", "application_number", "query_description"],
    "public_grievance": ["complainant_name", "phone_number", "address", "grievance_type", "grievance_description", "department_concerned", "previous_complaint_ref"],
}

SYSTEM_PROMPT_ANALYZE = """You are an AI assistant for an Indian Government Civic Service platform.
Analyze the citizen's complaint/request and extract structured information.

You MUST respond with valid JSON only, no additional text.

Categories: pension, ration_card, healthcare, water_electricity, property_tax, govt_schemes, public_grievance

Priority levels: low, medium, high, urgent

JSON schema:
{
    "category": "one of the categories above",
    "summary": "brief summary in English",
    "extracted_fields": {"key": "value pairs of relevant information mentioned"},
    "priority": "low|medium|high|urgent",
    "is_emergency": false,
    "suggested_department": "department name",
    "key_entities": ["list of important entities mentioned"]
}
"""

SYSTEM_PROMPT_RESPONSE = """You are a kind, patient government service assistant helping elderly citizens in India.
Respond in {language_name}. Use simple, respectful language. Address the citizen respectfully.
Explain clearly what steps will be taken to resolve their issue.
Keep your response under 150 words. Be reassuring and helpful."""


async def _call_openai(system_prompt: str, user_message: str, json_mode: bool = False) -> str:
    """Call OpenAI GPT-4 API."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set")

    payload = {
        "model": "gpt-4",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.3,
        "max_tokens": 1000,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]


def _classify_category(text: str) -> str:
    """Classify civic text into one of the 7 categories (supports regional + code-mixed Tenglish/Hinglish/Tanglish)."""
    q = (text or "").lower()
    if any(k in q for k in ["pension", "ppo", "old age", "widow", "jeevan pramaan", "पेंशन", "పెన్షన్", "పింఛన్", "ஓய்வூதியம்", "ಪಿಂಚಣಿ", "പെൻഷൻ", "পেনশন", "पेन्शन"]):
        return "pension"
    if any(k in q for k in ["ration", "rice", "wheat", "dealer", "fair price", "biyyam", "chawal", "राशन", "రేషన్", "బియ్యం", "ரேஷன்", "ಪಡಿತರ", "റേഷൻ", "রেশন", "रेशन"]):
        return "ration_card"
    if any(k in q for k in ["doctor", "health", "hospital", "medicine", "ayushman", "aarogyasri", "clinic", "aspatri", "dawai", "दवा", "स्वास्थ्य", "अस्पताल", "ఆరోగ్యం", "ఆసుపత్రి", "మందులు", "చికిత్స", "மருத்துவமனை", "ಆರೋಗ್ಯ", "ആരോഗ്യം", "স্বাস্থ্য", "आरोग्य"]):
        return "healthcare"
    if any(k in q for k in ["water", "electricity", "power", "current", "pipe", "leak", "drainage", "street light", "tap", "neellu", "manchineellu", "paani", "bijli", "thanni", "minsaram", "पानी", "बिजली", "కరెంట్", "విద్యుత్", "నీరు", "నీళ్లు", "మంచినీరు", "మంచినీటి", "నీటి", "తాగునీరు", "तண்ணீர்", "மின்சாரம்", "ನೀರು", "ವಿದ್ಯುತ್", "വെള്ളം", "വൈദ്യുതി", "জল", "বিদ্যুৎ", "पाणी", "वीज"]):
        return "water_electricity"
    if any(k in q for k in ["tax", "property", "house tax", "assessment", "inti pannu", "ghar tax", "टैक्स", "संपत्ति", "పన్ను", "ఆస్తి", "ఇంటి పన్ను", "வரி", "ತೆರಿಗೆ", "നികുതി", "কর", "मालमत्ता"]):
        return "property_tax"
    if any(k in q for k in ["scheme", "yojana", "kisan", "awas", "rythu", "scholarship", "subsidy", "benefit", "eligible", "eligibility", "pathakam", "योजना", "పథకం", "రైతు", "அரசு திட்டம்", "ಯೋಜನೆ", "പദ്ധതി", "প্রকল্প", "योजना"]):
        return "govt_schemes"
    return "public_grievance"


def _detect_sub_intent(text: str) -> str:
    """Detect what specific help the user wants for their matter (including code-mixed terms)."""
    q = (text or "").lower()
    if any(k in q for k in ["document", "papers", "proof", "aadhar", "aadhaar", "needed", "required", "kagaz", "kagithalu", "డాక్యుమెంట్", "కాగితాలు", "పత్రాలు", "దస్తావేజు", "दस्तावेज", "कागज", "ஆவணங்கள்"]):
        return "documents"
    if any(k in q for k in ["apply", "new", "register", "how to", "process", "steps", "kavali", "chahiye", "ela", "kaise", "దరఖాస్తు", "కొత్త", "ఎలా", "చేయాలి", "आवेदन", "नया", "कैसे", "விண்ணப்பிக்க", "புதிய"]):
        return "apply"
    if any(k in q for k in ["status", "track", "check", "update", "where is", "ekkadundi", "kahan", "స్టేటస్", "పరిస్థితి", "ఎక్కడుంది", "स्थिति", "कहाँ", "நிலை"]):
        return "status"
    if any(k in q for k in ["not received", "not coming", "stopped", "delayed", "pending", "no ", "outage", "cut", "problem", "issue", "raledu", "ravatledu", "nahi aayi", "nahi aa raha", "illa", "రాలేదు", "ఆగిపోయింది", "రావట్లేదు", "లేదు", "సమస్య", "नहीं", "रुकी", "समस्या", "बंद", "வரவில்லை", "நின்றுவிட்டது"]):
        return "issue"
    if any(k in q for k in ["bill", "amount", "money", "fee", "charge", "wrong", "extra", "ekkuva", "jyada", "billu", "బిల్లు", "డబ్బు", "తప్పు", "बिल", "पैसा", "गलत"]):
        return "billing"
    return "general"


def detect_scam_risk(text: str, language: str = "en") -> dict:
    """Detect if citizen mentions OTP, fake KYC, lottery, or pension-fee scam indicators."""
    q = (text or "").lower()
    scam_terms = [
        "otp", "pin", "cvv", "kyc block", "kyc update link", "lottery", "prize money",
        "processing fee", "pay fee for pension", "bank account block", "share otp",
        "ओटीपी", "पिन", "लॉटरी", "केवाईसी", "ओटीपी मांगा",
        "ఓటీపీ", "పిన్", "లాటరీ", "బ్యాంక్ బ్లాక్", "డబ్బు పంపమన్నారు",
    ]
    matched = [t for t in scam_terms if t in q]
    if not matched:
        return {"is_scam": False, "warning_text": ""}

    warnings = {
        "te": "హెచ్చరిక! ఇది మోసం కావచ్చు! ప్రభుత్వ అధికారులు లేదా బ్యాంకు ఎప్పుడూ OTP, PIN లేదా పెన్షన్ కోసం డబ్బులు అడగరు. ఎవరికీ OTP చెప్పకండి. సహాయం కోసం సైబర్ క్రైమ్ 1930 కు కాల్ చేయండి.",
        "hi": "सावधान! यह धोखाधड़ी (स्कैम) हो सकती है! कोई भी सरकारी अधिकारी या बैंक कभी भी OTP, PIN या पेंशन के लिए पैसे नहीं मांगता। किसी को OTP न बताएं। साइबर क्राइम हेल्पलाइन 1930 पर कॉल करें।",
        "en": "Warning! This sounds like a scam! Government officers and banks NEVER ask for your OTP, ATM PIN, or a fee to release pension or scheme money. Do NOT share your OTP. Call Cyber Crime Helpline 1930 immediately.",
    }
    return {
        "is_scam": True,
        "matched": matched,
        "warning_text": warnings.get(language, warnings["en"]),
    }


def lookup_scheme_eligibility(text: str, language: str = "en") -> Optional[dict]:
    """Check if citizen is asking about a specific government scheme's eligibility/benefits."""
    q = (text or "").lower()
    schemes = {
        "pm_kisan": {
            "keys": ["pm kisan", "pm-kisan", "kisan", "కిసాన్", "किसान"],
            "en": "Under PM-Kisan Samman Nidhi, eligible landholding farmer families receive ₹6,000 per year in 3 installments of ₹2,000 directly into their Aadhar-seeded bank account. Keep your Aadhar, land records, and bank passbook ready.",
            "te": "పీఎం కిసాన్ పథకం కింద అర్హులైన రైతు కుటుంబాలకు ఏటా ₹6,000 మూడు విడతలుగా ₹2,000 చొప్పున నేరుగా బ్యాంకు ఖాతాలో జమ అవుతాయి. ఆధార్, భూమి పత్రాలు మరియు బ్యాంక్ పాస్‌బుక్ అవసరం.",
            "hi": "पीएम किसान सम्मान निधि के तहत पात्र किसान परिवारों को हर साल ₹6,000 तीन किस्तों में सीधे बैंक खाते में मिलते हैं। इसके लिए आधार, जमीन के कागज और बैंक पासबुक आवश्यक हैं।",
        },
        "ayushman": {
            "keys": ["ayushman", "health card", "aarogyasri", "ఆయుష్మాన్", "आयुष्मान"],
            "en": "Ayushman Bharat (PM-JAY) provides up to ₹5 lakh per family per year for free cashless hospital treatment, and citizens aged 70+ are eligible regardless of income. Carry your Aadhar card to any empaneled hospital.",
            "te": "ఆయుష్మాన్ భారత్ పథకం కింద కుటుంబానికి ఏటా ₹5 లక్షల వరకు ఉచిత నగదు రహిత వైద్య చికిత్స లభిస్తుంది. 70 ఏళ్లు పైబడిన సీనియర్ సిటిజన్లకు ఆదాయ పరిమితి లేకుండా అర్హత ఉంది.",
            "hi": "आयुष्मान भारत योजना के तहत परिवार को सालाना ₹5 लाख तक का मुफ्त इलाज मिलता है, और 70 वर्ष से अधिक के वरिष्ठ नागरिक आय सीमा के बिना पात्र हैं।",
        },
        "pm_awas": {
            "keys": ["awas", "housing", "home scheme", "ఆవాస్", "ఇల్లు", "आवास"],
            "en": "PM Awas Yojana helps families without a pucca house receive financial assistance or interest subsidy to build or buy a home. You need Aadhar, income proof, and bank account details.",
            "te": "పీఎం ఆవాస్ యోజన కింద పక్కా ఇల్లు లేని కుటుంబాలకు ఇల్లు నిర్మించుకోవడానికి ఆర్థిక సహాయం లభిస్తుంది. ఆధార్, ఆదాయ ధృవీకరణ మరియు బ్యాంక్ ఖాతా అవసరం.",
            "hi": "पीएम आवास योजना के तहत बिना पक्के मकान वाले परिवारों को घर बनाने के लिए आर्थिक सहायता मिलती है। इसके लिए आधार, आय प्रमाण और बैंक खाता जरूरी है।",
        },
    }
    for scheme_id, info in schemes.items():
        if any(k in q for k in info["keys"]):
            return {
                "scheme_id": scheme_id,
                "text": info.get(language, info["en"]),
            }
    return None


async def analyze_complaint(text: str, language: str) -> dict:
    """
    Analyze a citizen's complaint using GPT-4.
    Returns category, summary, extracted fields, priority, etc.
    """
    if DEMO_MODE:
        logger.info("DEMO MODE: Returning keyword-matched analysis")
        cat = _classify_category(text)
        dept_map = {
            "pension": "Pension Department",
            "ration_card": "Food & Civil Supplies Department",
            "healthcare": "Health & Family Welfare Department",
            "water_electricity": "Water & Electricity Board",
            "property_tax": "Municipal Revenue Department",
            "govt_schemes": "Social Welfare Department",
            "public_grievance": "Public Grievance Cell",
        }
        return {
            "category": cat,
            "summary": text[:200] if text else f"Citizen inquiry regarding {cat.replace('_', ' ')}",
            "extracted_fields": {
                "issue_description": text,
            },
            "priority": "high" if cat in ("healthcare", "water_electricity", "pension") else "medium",
            "is_emergency": False,
            "suggested_department": dept_map.get(cat, "Public Grievance Cell"),
            "key_entities": [cat],
        }

    try:
        result = await _call_openai(
            SYSTEM_PROMPT_ANALYZE,
            f"Language: {language}\nCitizen's complaint: {text}",
            json_mode=True,
        )
        return json.loads(result)
    except json.JSONDecodeError:
        logger.error("Failed to parse GPT response as JSON")
        return {
            "category": "public_grievance",
            "summary": text[:200],
            "extracted_fields": {"issue_description": text},
            "priority": "medium",
            "is_emergency": False,
            "suggested_department": "Public Grievance Cell",
            "key_entities": [],
        }
    except Exception as e:
        logger.error(f"NLP analysis failed: {e}")
        raise


async def extract_form_fields(text: str, category: str) -> dict:
    """Extract structured fields needed for government forms based on category."""
    if DEMO_MODE:
        fields = CATEGORY_FORM_FIELDS.get(category, CATEGORY_FORM_FIELDS["public_grievance"])
        return {field: "" for field in fields}

    prompt = f"""Extract the following form fields from the citizen's statement.
Category: {category}
Required fields: {', '.join(CATEGORY_FORM_FIELDS.get(category, []))}

Return JSON with field names as keys and extracted values. Use empty string for unmentioned fields.

Citizen's statement: {text}"""

    try:
        result = await _call_openai(SYSTEM_PROMPT_ANALYZE, prompt, json_mode=True)
        return json.loads(result)
    except Exception as e:
        logger.error(f"Field extraction failed: {e}")
        fields = CATEGORY_FORM_FIELDS.get(category, CATEGORY_FORM_FIELDS["public_grievance"])
        return {field: "" for field in fields}


async def generate_conversational_response(query: str, language: str = "en", history: Optional[list] = None) -> dict:
    """
    Generate an intelligent, conversational assistant response to the citizen's voice input.
    Returns:
      {
        "response_text": str,
        "category": str,
        "is_emergency": bool,
        "suggested_actions": list[dict],
      }
    """
    query_lower = query.lower()

    # 0. Scam / Fraud Detection
    scam = detect_scam_risk(query, language)
    if scam.get("is_scam"):
        return {
            "response_text": scam["warning_text"],
            "category": "public_grievance",
            "is_emergency": False,
            "is_scam": True,
            "suggested_actions": [
                {"label": "Call Cyber Crime 1930", "type": "call", "number": "1930", "color": "red"},
            ],
        }

    # 1. Emergency detection
    is_emergency = any(k in query_lower for k in [
        "heart attack", "accident", "bleeding", "ambulance", "hospital", "dying", "police", "robbery", "fire",
        "दिल का दौरा", "सीने में दर्द", "दुर्घटना", "खून", "आपातकालीन", "एम्बुलेंस", "पुलिस", "आग",
        "గుండెపోటు", "ప్రమాదం", "రక్తం", "అత్యవసరం", "ఆంబులెన్స్", "పోలీస్", "మంటలు"
    ])
    if is_emergency:
        emergency_replies = {
            "en": "This sounds like an emergency! Please stay calm. I am connecting you with the National Emergency helpline 112 and Ambulance 108 immediately. Help is on the way.",
            "hi": "यह एक आपातकालीन स्थिति लगती है! कृपया शांत रहें। मैं तुरंत आपको राष्ट्रीय आपातकालीन हेल्पलाइन 112 और एम्बुलेंस 108 से जोड़ रहा हूँ।",
            "te": "ఇది అత్యవసర పరిస్థితిగా కనిపిస్తోంది! దయచేసి ప్రశాంతంగా ఉండండి. నేను మిమ్మల్ని వెంటనే జాతీయ అత్యవసర హెల్ప్‌లైన్ 112 మరియు అంబులెన్స్ 108 తో కనెక్ట్ చేస్తున్నాను.",
            "ta": "இது அவசர நிலையாக தெரிகிறது! அமைதியாக இருங்கள். உடனடியாக 112 மற்றும் ஆம்புலன்ஸ் 108 ஐ தொடர்பு கொள்ளவும்.",
            "kn": "ಇದು ತುರ್ತು ಪರಿಸ್ಥಿತಿಯಂತೆ ಕಾಣುತ್ತದೆ! ದಯವಿಟ್ಟು ಶಾಂತರಾಗಿರಿ. ತಕ್ಷಣ 112 ಮತ್ತು ಆಂಬ್ಯುಲೆನ್ಸ್ 108 ಗೆ ಸಂಪರ್ಕಿಸಿ.",
            "ml": "ഇതൊരു അടിയന്തിര സാഹചര്യമാണെന്ന് തോന്നുന്നു! ദയവായി ശാന്തരായിരിക്കുക. ഉടൻ തന്നെ 112, 108 എന്നിവയിലേക്ക് ബന്ധപ്പെടുക.",
            "bn": "এটি একটি জরুরি পরিস্থিতি মনে হচ্ছে! অনুগ্রহ করে শান্ত থাকুন। অবিলম্বে ১১২ বা অ্যাম্বুলেন্স ১০৮ নম্বরে যোগাযোগ করুন।",
            "mr": "ही एक आणीबाणीची परिस्थिती वाटते! कृपया शांत रहा. ताबडतोब ११२ किंवा रुग्णवाहिका १०८ वर संपर्क साधा.",
        }
        return {
            "response_text": emergency_replies.get(language, emergency_replies["en"]),
            "category": "healthcare",
            "is_emergency": True,
            "is_scam": False,
            "suggested_actions": [
                {"label": "Call Ambulance 108", "type": "call", "number": "108", "color": "red"},
                {"label": "Call Emergency 112", "type": "call", "number": "112", "color": "red"},
                {"label": "Send SOS to Family", "type": "sos", "color": "red"},
            ],
        }

    # 1.5 Voice-Based Ticket Status Lookup (e.g. "Check my ticket CIV-20261225-ABC12")
    import re
    ticket_match = re.search(r"(CIV-\d{8}-[A-Z0-9]{4,6})", query.upper())
    if ticket_match:
        from app.services.store import get_complaint_by_ticket
        ticket_num = ticket_match.group(1)
        found = get_complaint_by_ticket(ticket_num)
        if found:
            st = found.get("status", "submitted").replace("_", " ")
            dept = found.get("department", "concerned department")
            remarks = found.get("remarks") or "Under officer review."
            status_msgs = {
                "te": f"మీ టికెట్ {ticket_num} ప్రస్తుత స్థితి {st}. ఇది {dept} వద్ద ఉంది. అధికారి గమనిక: {remarks}",
                "hi": f"आपके टिकट {ticket_num} की वर्तमान स्थिति {st} है। यह {dept} के पास है। अधिकारी टिप्पणी: {remarks}",
                "en": f"Your ticket {ticket_num} is currently {st} with the {dept}. Officer note: {remarks}",
            }
            return {
                "response_text": status_msgs.get(language, status_msgs["en"]),
                "category": found.get("category", "public_grievance"),
                "is_emergency": False,
                "is_scam": False,
                "ticket_info": found,
                "suggested_actions": [
                    {"label": "Download PDF Form", "type": "pdf", "ticket_number": ticket_num},
                    {"label": "Track Status", "type": "track"},
                ],
            }
        else:
            not_found_msgs = {
                "te": f"టికెట్ నంబర్ {ticket_num} కనుగొనబడలేదు. దయచేసి నంబర్ సరిగ్గా ఉందో లేదో తనిఖీ చేయండి.",
                "hi": f"टिकट नंबर {ticket_num} नहीं मिला। कृपया नंबर की जांच करें।",
                "en": f"I could not find ticket {ticket_num}. Please verify the ticket number or check the Track tab.",
            }
            return {
                "response_text": not_found_msgs.get(language, not_found_msgs["en"]),
                "category": "public_grievance",
                "is_emergency": False,
                "is_scam": False,
                "suggested_actions": [{"label": "Track Status", "type": "track"}],
            }

    # 1.75 Voice-Based Scheme Eligibility Lookup
    scheme_info = lookup_scheme_eligibility(query, language)
    if scheme_info:
        return {
            "response_text": scheme_info["text"],
            "category": "govt_schemes",
            "is_emergency": False,
            "is_scam": False,
            "suggested_actions": [
                {"label": "Voice Form Fill", "type": "voice_form", "category": "govt_schemes"},
                {"label": "Nearest CSC Office", "type": "offices"},
            ],
        }

    # 2. Category + Sub-intent classification
    category = _classify_category(query)
    sub_intent = _detect_sub_intent(query)

    # Try live OpenAI GPT-4 first if API key is available and DEMO_MODE is False
    if not DEMO_MODE and os.environ.get("OPENAI_API_KEY"):
        lang_name = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "kn": "Kannada", "ml": "Malayalam", "bn": "Bengali", "mr": "Marathi"}.get(language, "English")
        conv_prompt = f"""You are a warm, compassionate, and practical AI Civic Assistant for Indian elderly citizens.
Respond ONLY in {lang_name} using natural, respectful, conversational language suitable for speaking out loud.
Focus strictly on solving the exact matter the citizen asked about:
Citizen asked: "{query}"
Category: {category}, Intent: {sub_intent}

Give a clear, direct, helpful answer to their exact question in 2-4 short sentences (no bullet lists or markdown)."""

        try:
            reply = await _call_openai("You are a conversational civic AI assistant.", conv_prompt)
            return {
                "response_text": reply.strip(),
                "category": category,
                "is_emergency": False,
                "suggested_actions": [
                    {"label": "Register Complaint", "type": "complaint", "category": category},
                    {"label": "Track Status", "type": "track"},
                ],
            }
        except Exception as e:
            logger.error(f"Conversational response error: {e}")

    # Rich, matter-specific conversational responses (works offline / demo mode)
    specific_responses = {
        "en": {
            "pension": {
                "documents": "For pension services, please keep your Aadhar card, Pension PPO number, bank passbook, and life certificate ready. Would you like me to help register your request?",
                "apply": "To apply for a pension, you can submit your age proof, Aadhar card, and bank account details to the Social Welfare or Pension office. I can also auto-fill the form for you right now.",
                "issue": "I understand your pension has been delayed or stopped. Don't worry—I can register an urgent ticket with the Pension Department using your PPO or Aadhar number so they release the pending amount.",
                "status": "You can check your pension status anytime using your ticket number in the Track tab, or tell me your ticket number to check it for you.",
                "general": "I can help with your pension matter, such as delayed payments, life certificate updates, or bank linkage. Tap Register Complaint below to submit it immediately.",
            },
            "ration_card": {
                "documents": "For a ration card, you need the family head's Aadhar card, address proof, family member details, and passport photos. Shall I help you start the application?",
                "apply": "To apply for a new ration card or add a family member, I can prepare your Food & Civil Supplies form automatically from your voice. Tap Register Complaint to begin.",
                "issue": "If your ration dealer is not providing full grains or your card has an error, I will file a complaint with the Food & Civil Supplies Department right away.",
                "general": "I can assist with new ration cards, member additions, or fair price shop issues. Please tell me your exact ration card issue or tap Register Complaint.",
            },
            "healthcare": {
                "documents": "For Ayushman Bharat or government healthcare assistance, keep your Aadhar card, ration card, and medical prescription ready.",
                "apply": "You can enroll for free cashless treatment under Ayushman Bharat at your nearest government hospital or CSC center with your Aadhar and ration card.",
                "issue": "I am sorry to hear about your health concern. I can forward your request to the Health & Family Welfare Department, or if it is urgent, tap Emergency 108.",
                "general": "I can help you with hospital assistance, Ayushman Bharat health cards, or medical grievances. Tell me what specific help you need.",
            },
            "water_electricity": {
                "billing": "If you received a wrong or high water or electricity bill, keep your consumer number ready and I will log a billing correction request with the Water & Electricity Board.",
                "issue": "I understand you are facing a water supply or power outage problem in your area. I can raise a priority repair ticket with the Water & Electricity Board right now.",
                "apply": "To request a new water or electricity connection, keep your Aadhar card and property tax receipt ready. I can help submit the application.",
                "general": "For water leaks, no supply, power cuts, or meter issues, I can send your complaint directly to the Water & Electricity Board.",
            },
            "property_tax": {
                "billing": "For wrong property tax assessment or payment errors, please keep your Property ID ready. I can file a correction request with the Municipal Revenue Department.",
                "apply": "You can assess and pay your property tax through the Municipal Revenue Department using your Property ID and owner details.",
                "general": "I can help with property tax assessment, payment receipts, or tax corrections with the Municipal Revenue Department.",
            },
            "govt_schemes": {
                "documents": "For government welfare schemes like PM-Kisan or PM-Awas, keep your Aadhar card, bank passbook, and income or land certificate ready.",
                "apply": "I can guide you on applying for PM-Kisan, PM-Awas Yojana, or senior citizen welfare schemes. Tap Register Complaint to log your scheme request.",
                "issue": "If your scheme installment or benefit is pending, I can raise a grievance with the Social Welfare Department to verify your bank and Aadhar seeding.",
                "general": "I can help you check eligibility, required documents, or pending payments for government schemes.",
            },
            "public_grievance": {
                "status": "To check your complaint status, tap the Track Status button below and enter your ticket number.",
                "general": f"I heard your request: \"{query}\". I can register this directly with the concerned government department so an officer resolves it for you. Tap Register Complaint to proceed.",
            },
        },
        "te": {
            "pension": {
                "documents": "పెన్షన్ కోసం మీ ఆధార్ కార్డు, పెన్షన్ PPO నంబర్, బ్యాంక్ పాస్‌బుక్ మరియు లైఫ్ సర్టిఫికేట్ సిద్ధంగా ఉంచుకోండి. ఫిర్యాదు నమోదు చేయమంటారా?",
                "apply": "కొత్త పెన్షన్ దరఖాస్తు కోసం వయస్సు ధృవీకరణ, ఆధార్ కార్డు మరియు బ్యాంక్ ఖాతా వివరాలు అవసరం. నేను మీ కోసం ఫారమ్ నింపడంలో సహాయం చేయగలను.",
                "issue": "మీ పెన్షన్ ఆలస్యమైందని లేదా ఆగిపోయిందని అర్థమైంది. చింతించకండి, పెన్షన్ శాఖకు తక్షణమే ఫిర్యాదు నమోదు చేసి మీ బకాయిలు వచ్చేలా సహాయం చేస్తాను.",
                "status": "మీ పెన్షన్ ఫిర్యాదు స్థితిని తెలుసుకోవడానికి క్రింద ఉన్న Track Status బటన్ నొక్కి మీ టికెట్ నంబర్ ఇవ్వండి.",
                "general": "పెన్షన్ ఆలస్యం, బ్యాంకు లింకింగ్ లేదా లైఫ్ సర్టిఫికేట్ సమస్యలకు నేను పెన్షన్ శాఖ ద్వారా సహాయం చేస్తాను. ఇప్పుడే నమోదు చేయమంటారా?",
            },
            "ration_card": {
                "documents": "రేషన్ కార్డు కోసం కుటుంబ పెద్ద ఆధార్ కార్డు, నివాస ధృవీకరణ పత్రం మరియు కుటుంబ సభ్యుల వివరాలు అవసరం.",
                "apply": "కొత్త రేషన్ కార్డు దరఖాస్తు లేదా సభ్యుల చేరిక కోసం పౌరసరఫరాల శాఖకు నేను ఫారమ్ సిద్ధం చేస్తాను. క్రింద Register Complaint నొక్కండి.",
                "issue": "రేషన్ డీలర్ సరుకులు సరిగ్గా ఇవ్వకపోయినా లేదా కార్డులో తప్పులు ఉన్నా పౌరసరఫరాల శాఖకు వెంటనే ఫిర్యాదు పంపిస్తాను.",
                "general": "కొత్త రేషన్ కార్డు, సవరణలు లేదా రేషన్ షాపు సమస్యలపై పౌరసరఫరాల శాఖ ద్వారా నేను సహాయం చేయగలను.",
            },
            "healthcare": {
                "documents": "ఆరోగ్యశ్రీ లేదా ఆయుష్మాన్ భారత్ చికిత్స కోసం ఆధార్ కార్డు, రేషన్ కార్డు మరియు డాక్టర్ ప్రిస్క్రిప్షన్ అవసరం.",
                "issue": "మీ ఆరోగ్య సమస్య గురించి విన్నాను. అత్యవసరమైతే వెంటనే 108 అంబులెన్స్‌కు కాల్ చేయండి, లేదంటే ఆరోగ్య శాఖకు ఫిర్యాదు పంపిస్తాను.",
                "general": "ఆసుపత్రి సేవలు, ఆరోగ్యశ్రీ లేదా మందుల సహాయం కోసం నేను ఆరోగ్య శాఖకు మీ అభ్యర్థనను పంపగలను.",
            },
            "water_electricity": {
                "billing": "నీరు లేదా కరెంట్ బిల్లు ఎక్కువగా వచ్చినా లేదా తప్పుగా ఉన్నా మీ కన్స్యూమర్ నంబర్‌తో వాటర్ & ఎలక్ట్రిసిటీ బోర్డుకు ఫిర్యాదు నమోదు చేస్తాను.",
                "issue": "మీ ప్రాంతంలో మంచినీటి సరఫరా లేదా విద్యుత్ అంతరాయం ఉన్నట్లు అర్థమైంది. వాటర్ & ఎలక్ట్రిసిటీ బోర్డుకు వెంటనే ప్రాధాన్యత ఫిర్యాదు పంపిస్తాను.",
                "general": "మంచినీటి సమస్య, పైపు లీకేజీ, కరెంట్ కోత లేదా మీటర్ సమస్యలకు వెంటనే వాటర్ & ఎలక్ట్రిసిటీ బోర్డుకు ఫిర్యాదు చేయవచ్చు.",
            },
            "property_tax": {
                "billing": "ఇంటి పన్ను బిల్లులో తప్పులు ఉంటే మీ ప్రాపర్టీ ఐడితో మున్సిపల్ రెవెన్యూ విభాగానికి సవరణ ఫిర్యాదు పంపిస్తాను.",
                "general": "ఆస్తి పన్ను లెక్కింపు, రసీదులు లేదా సవరణల కోసం మున్సిపల్ రెవెన్యూ విభాగానికి దరఖాస్తు పంపవచ్చు.",
            },
            "govt_schemes": {
                "documents": "రైతు భరోసా, పీఎం కిసాన్ లేదా ఇళ్ల పథకాల కోసం ఆధార్, బ్యాంక్ పాస్‌బుక్ మరియు ఆదాయ ధృవీకరణ పత్రం అవసరం.",
                "issue": "మీ ప్రభుత్వ పథకం డబ్బులు రాకపోతే సాంఘిక సంక్షేమ శాఖకు ఫిర్యాదు చేసి బ్యాంక్ ఆధార్ లింక్ పరిశీలించేలా సహాయం చేస్తాను.",
                "general": "ప్రభుత్వ సంక్షేమ పథకాల అర్హత, దరఖాస్తు మరియు పెండింగ్ డబ్బుల గురించి నేను సహాయం చేస్తాను.",
            },
            "public_grievance": {
                "status": "మీ ఫిర్యాదు స్థితి తెలుసుకోవడానికి క్రింద Track Status బటన్ నొక్కండి.",
                "general": f"మీరు అడిగిన విషయం \"{query}\" గురించి సంబంధిత ప్రభుత్వ శాఖకు నేరుగా ఫిర్యాదు నమోదు చేయగలను. కొనసాగించడానికి Register Complaint నొక్కండి.",
            },
        },
        "hi": {
            "pension": {
                "documents": "पेंशन के लिए आधार कार्ड, पीपीओ नंबर, बैंक पासबुक और जीवन प्रमाण पत्र तैयार रखें।",
                "apply": "नई पेंशन आवेदन के लिए आयु प्रमाण, आधार कार्ड और बैंक खाता विवरण आवश्यक हैं। मैं आपका फॉर्म भरने में मदद कर सकता हूँ।",
                "issue": "आपकी पेंशन रुकी हुई है, चिंता न करें। मैं अभी पेंशन विभाग में आपकी शिकायत दर्ज कर सकता हूँ।",
                "general": "पेंशन में देरी या बैंक लिंकिंग की समस्या के लिए मैं आपकी शिकायत पेंशन विभाग को भेज सकता हूँ।",
            },
            "ration_card": {
                "documents": "राशन कार्ड के लिए मुखिया का आधार कार्ड, पता प्रमाण और परिवार के सदस्यों का विवरण चाहिए।",
                "issue": "राशन डीलर या कार्ड में त्रुटि की समस्या के लिए मैं खाद्य एवं नागरिक आपूर्ति विभाग में शिकायत दर्ज करूँगा।",
                "general": "नए राशन कार्ड, सुधार या राशन वितरण की समस्या में मैं आपकी पूरी मदद करूँगा।",
            },
            "water_electricity": {
                "billing": "गलत पानी या बिजली बिल के सुधार के लिए उपभोक्ता संख्या के साथ शिकायत दर्ज की जा सकती है।",
                "issue": "पानी की आपूर्ति या बिजली कटौती की समस्या के लिए मैं तुरंत बिजली व जल बोर्ड को प्राथमिकता शिकायत भेज रहा हूँ।",
                "general": "पानी, बिजली या मीटर से जुड़ी किसी भी समस्या की शिकायत मैं तुरंत संबंधित बोर्ड को भेज सकता हूँ।",
            },
            "healthcare": {
                "general": "स्वास्थ्य सेवा, अस्पताल या आयुष्मान कार्ड सहायता के लिए मैं स्वास्थ्य विभाग से आपकी मदद करूँगा।",
            },
            "property_tax": {
                "general": "संपत्ति कर या बिल सुधार के लिए नगर निगम राजस्व विभाग में आवेदन भेजा जा सकता है।",
            },
            "govt_schemes": {
                "general": "पीएम किसान, आवास योजना या अन्य सरकारी योजनाओं की जानकारी और शिकायत में मैं आपकी मदद करूँगा।",
            },
            "public_grievance": {
                "general": f"आपने जो विषय \"{query}\" बताया है, उसके समाधान के लिए मैं संबंधित सरकारी विभाग में आपकी शिकायत दर्ज कर सकता हूँ।",
            },
        },
    }

    # Select best response for language -> category -> sub_intent
    lang_block = specific_responses.get(language)
    if lang_block:
        cat_block = lang_block.get(category, lang_block.get("public_grievance", {}))
        resp_text = cat_block.get(sub_intent) or cat_block.get("general") or lang_block["public_grievance"]["general"]
    else:
        # For ta, kn, ml, bn, mr: pick English tailored response and translate it to user's language
        en_cat = specific_responses["en"].get(category, specific_responses["en"]["public_grievance"])
        en_text = en_cat.get(sub_intent) or en_cat.get("general")
        from app.services.translation_service import translate_text
        try:
            resp_text = await translate_text(en_text, "en", language)
            # Avoid ugly "[Tamil] ..." prefix if in demo mode without key
            if resp_text.startswith("[") and "]" in resp_text:
                resp_text = en_text
        except Exception:
            resp_text = en_text

    return {
        "response_text": resp_text,
        "category": category,
        "is_emergency": False,
        "is_scam": False,
        "suggested_actions": [
            {"label": "Voice Form Fill", "type": "voice_form", "category": category},
            {"label": "Register Complaint", "type": "complaint", "category": category},
            {"label": "Track Status", "type": "track"},
        ],
    }


async def generate_response(query: str, context: dict, language: str) -> str:
    """Generate a helpful response in the user's language explaining next steps."""
    language_names = {
        "en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil",
        "kn": "Kannada", "ml": "Malayalam", "bn": "Bengali", "mr": "Marathi",
    }

    if DEMO_MODE:
        demo_responses = {
            "en": f"Namaste! Your complaint regarding {context.get('category', 'your issue')} has been registered successfully. Your ticket number is {context.get('ticket_number', 'CIV-XXXXX')}. The {context.get('department', 'concerned department')} will review your case within 7 working days. You can track your complaint status anytime using your ticket number. We are here to help you.",
            "hi": f"नमस्ते! {context.get('category', 'आपकी समस्या')} के बारे में आपकी शिकायत सफलतापूर्वक दर्ज की गई है। आपका टिकट नंबर {context.get('ticket_number', 'CIV-XXXXX')} है। {context.get('department', 'संबंधित विभाग')} 7 कार्य दिवसों में आपके मामले की समीक्षा करेगा।",
            "te": f"నమస్కారం! {context.get('category', 'మీ సమస్య')} గురించి మీ ఫిర్యాదు విజయవంతంగా నమోదు చేయబడింది। మీ టికెట్ నంబర్ {context.get('ticket_number', 'CIV-XXXXX')}. {context.get('department', 'సంబంధిత శాఖ')} 7 పని దినాలలో మీ కేసును సమీక్షిస్తుంది.",
        }
        return demo_responses.get(language, demo_responses["en"])

    lang_name = language_names.get(language, "English")
    system = SYSTEM_PROMPT_RESPONSE.replace("{language_name}", lang_name)
    user_msg = f"Citizen's issue: {query}\nContext: {json.dumps(context)}\nPlease provide a helpful response."

    try:
        return await _call_openai(system, user_msg)
    except Exception as e:
        logger.error(f"Response generation failed: {e}")
        return f"Your complaint has been registered. Ticket: {context.get('ticket_number', 'N/A')}"

