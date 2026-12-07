import base64
import html
import io
import wave
import os
import re
import tempfile
import zipfile
import pdfplumber


import streamlit as st
from sarvamai import SarvamAI

# 0. Page setup: centered layout reads well on phones
st.set_page_config(page_title="DentSpeak", page_icon="🦷", layout="wide",
                   initial_sidebar_state="auto")

# 0b. Dental clinic look: fonts, colours, cards, sidebar menu
# Colours: #0E7A6C = main teal (passes contrast with white text),
#          #0E8F7E = lighter teal for lines and icons, #F5FBFA = page background.
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
html { font-size: 17px; }
html, body, .stApp, .stMarkdown, button, input, textarea { font-family: 'Poppins', sans-serif; }
.stApp { background: #F5FBFA; }
/* Start below Streamlit's invisible top strip, so the Home button can be tapped */
.block-container { max-width: 1120px; padding-top: 3.6rem; padding-bottom: 3rem; }
#MainMenu, footer, header [data-testid="stToolbar"] { visibility: hidden; }
.stMarkdown p, .stMarkdown li { font-size: 1rem; line-height: 1.6; }
[data-testid="stCaptionContainer"], .stCaption { color: #4A6468 !important; font-size: 0.9rem; }
[data-testid="stWidgetLabel"] p { font-size: 0.95rem; color: #1E3B3F; font-weight: 500; }
.ds-svg { display:inline-block; vertical-align:middle; }

/* Sidebar */
section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E3F1EF; }
.ds-logo { display:flex; align-items:center; gap:10px; margin: 4px 0 18px; }
.ds-logo svg { width:44px; height:44px; }
.ds-logo b { display:block; font-size:1.35rem; color:#0F2F35; line-height:1.1; }
.ds-logo span { font-size:0.75rem; color:#4A6468; }
section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 4px; width: 100%; }
section[data-testid="stSidebar"] [data-testid="stRadio"] > div { width: 100%; }
section[data-testid="stSidebar"] div[role="radiogroup"] label {
  padding: 11px 14px; border-radius: 12px; width: 100%; box-sizing: border-box; margin: 0; cursor: pointer;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child { display: none; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {
  background: #E4F5F2; border-left: 4px solid #0E8F7E; font-weight: 600; color: #0E6F62;
}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background: #F0FAF8; }
.ds-side-card { background:#EAF7F4; border-radius:16px; padding:18px 12px; text-align:center;
  color:#2E5A57; font-size:0.85rem; margin-top: 18px; }

/* Home hero */
.ds-home-hero { display:flex; align-items:center; justify-content:space-between; gap: 16px; padding: 0 0 12px; }
.ds-hello { font-size:1.3rem; font-weight:600; color:#0F2F35; }
.ds-home-hero h1 { font-size:2.4rem; line-height:1.15; color:#0F2F35; font-weight:700; margin:4px 0 10px; padding:0; }
.ds-home-hero h1 .ds-green { color:#0E7A6C; }
.ds-home-hero p { color:#34514F; font-size:1.05rem; margin:0; }
.ds-hero-art { flex: 0 0 250px; background: radial-gradient(circle at 50% 50%, #DDF3EF 0%, rgba(245,251,250,0) 70%); }
.ds-hero-art svg { width:250px; height:230px; }

/* Cards */
.ds-card { background:#FFFFFF; border:1px solid #E3F1EF; border-radius:18px; padding:18px 20px;
  box-shadow: 0 4px 16px rgba(14,111,98,0.06); height:100%; }
.ds-intel { background:#E6F5F2; border-radius:20px; padding:20px 22px; margin: 18px 0 6px; }
.ds-intel h3 { margin:0 0 4px; font-size:1.15rem; color:#0F2F35 !important; display:flex; gap:8px; align-items:center; }
.ds-intel p { margin:0 0 14px; color:#34514F; }
.ds-feats { display:flex; gap:14px; flex-wrap:wrap; }
.ds-feat { flex:1 1 200px; display:flex; gap:10px; align-items:flex-start; }
.ds-feat b { display:block; font-weight:600; color:#0F2F35; font-size:0.95rem; }
.ds-feat small { color:#4A6468; font-size:0.85rem; }
.ds-ic { flex:0 0 auto; width:40px; height:40px; border-radius:12px; background:#E4F5F2;
  display:flex; align-items:center; justify-content:center; }
.ds-stat { display:flex; gap:14px; align-items:flex-start; }
.ds-stat-label { color:#4A6468; font-size:0.9rem; }
.ds-stat-value { color:#0F2F35; font-size:1.05rem; font-weight:600; line-height:1.4; }
.ds-page-title { font-size:1.8rem; font-weight:700; color:#0F2F35; margin: 0 0 2px; }
.ds-page-sub { color:#4A6468; margin-bottom: 16px; }
h2, h3, h4 { color:#0F2F35 !important; }
.ds-empty { background:#FFFFFF; border:2px dashed #BFE3DD; border-radius:20px; padding:26px 20px;
  text-align:center; color:#34514F; margin-bottom: 14px; }
.ds-empty b { display:block; font-size:1.2rem; color:#0F2F35; margin:10px 0 4px; }
.ds-ready { display:flex; gap:10px; align-items:center; background:#E4F5F2; border-radius:14px;
  padding:12px 16px; color:#0E6F62; font-weight:600; margin: 6px 0 12px; }
.ds-cta { display:block; }

/* Result: listen box, one card per finding, recommendation box */
.ds-listen-title { display:flex; gap:10px; align-items:center; font-size:1.2rem; font-weight:700;
  color:#0E6F62; margin: 16px 0 6px; }
[data-testid="stAudio"] audio, audio { width:100%; height:56px; }
.ds-find { background:#FFFFFF; border:1px solid #E3F1EF; border-left:5px solid #9FD9CF;
  border-radius:14px; padding:12px 16px; margin:8px 0; line-height:1.65; color:#1E3B3F; }
.ds-find b { color:#0E6F62; }
.ds-reco { background:#E4F5F2; border:2px solid #0E8F7E; border-radius:16px; padding:14px 18px;
  margin-top:14px; color:#0F2F35; font-weight:500; line-height:1.6; }
.ds-reco-label { display:flex; gap:8px; align-items:center; font-size:0.85rem; font-weight:700;
  color:#0E6F62; text-transform:uppercase; letter-spacing:.04em; margin-bottom:4px; }

/* One-sentence treatment explanation */
.ds-about { display:flex; gap:10px; align-items:flex-start; background:#FFFFFF; border:1px solid #CFE6E2;
  border-left:5px solid #0E8F7E; border-radius:14px; padding:12px 16px; margin:8px 0 6px;
  color:#1E3B3F; line-height:1.6; }

/* Visit cards with three subheadings */
.ds-visit { background:#FFFFFF; border:1px solid #E3F1EF; border-radius:16px; padding:14px 18px; margin:10px 0; }
.ds-visit.now { border:2px solid #0E8F7E; background:#F4FCFA; }
.ds-visit-h { font-weight:700; font-size:1.08rem; color:#0F2F35; margin-bottom:8px;
  display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
.ds-next { background:#0E7A6C; color:#FFFFFF; border-radius:999px; padding:2px 10px; font-size:0.8rem; font-weight:600; }
.ds-part { margin: 6px 0 4px; line-height:1.6; color:#1E3B3F; }
.ds-part-h { font-size:0.82rem; font-weight:700; color:#0E6F62; text-transform:uppercase; letter-spacing:.03em; }

/* Glossary word cards */
.ds-word { background:#FFFFFF; border:1px solid #E3F1EF; border-radius:12px; padding:10px 14px; margin:6px 0;
  color:#34514F; line-height:1.5; }
.ds-word b { color:#0F2F35; margin-right:10px; }
.ds-local { display:inline-block; background:#E4F5F2; color:#0E6F62; border-radius:999px; padding:1px 10px;
  font-weight:600; font-size:0.95rem; }

/* Step indicator while waiting */
.ds-steps { display:flex; flex-wrap:wrap; gap:6px; align-items:center; margin:12px 0; }
.ds-step { padding:7px 13px; border-radius:999px; font-size:0.9rem; background:#EEF4F3; color:#4A6468; }
.ds-step.done { background:#E4F5F2; color:#0E6F62; font-weight:600; }
.ds-step.now { background:#0E7A6C; color:#FFFFFF; font-weight:600; }
.ds-arrow { color:#7F9C99; }

/* Controls: big, easy to tap */
.stButton > button { border-radius: 999px; font-weight: 500; min-height: 48px; padding: 0.55rem 1.1rem;
  border: 1.5px solid #CFE6E2; background:#FFFFFF; color:#0F2F35; font-size: 1rem; }
.stButton > button:hover { border-color:#0E8F7E; color:#0E6F62; }
.stButton > button[kind="primary"] { background: #0E7A6C; border: none; color: white; font-weight:600; }
.stButton > button[kind="primary"]:hover { background:#0B6A5D; color:white; }
.stButton > button[kind="tertiary"] { border:none; background:transparent; color:#0E6F62; min-height: 40px;
  padding-left: 0; font-weight:600; }
.stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div, .stTextInput input {
  border-radius: 12px !important; border-color: #CFE6E2 !important; background:#FFFFFF; font-size: 1rem; }
.stSelectbox div[data-baseweb="select"] > div { min-height: 48px; }
[data-testid="stFileUploader"] section { border-radius: 16px !important; border: 2px dashed #BFE3DD !important;
  background:#FFFFFF !important; padding: 18px !important; }
[data-testid="stFileUploaderDropzoneInstructions"] { display: none; }  /* hides "200MB per file" */
[data-testid="stHeaderActionElements"] { display: none; }  /* hides the link icon next to headings */
[data-testid="stExpander"] { border-radius: 14px; border: 1px solid #CFE6E2; background:#FFFFFF; }

/* Jump buttons between My Reports and My Treatment Plan */
.st-key-to_plan .stButton > button, .st-key-to_report .stButton > button {
  border: 2px solid #0E7A6C; color: #0E6F62; font-weight: 600; background: #FFFFFF; }

/* Treatment timeline: one button per visit */
[class*="st-key-stage_"] .stButton > button { justify-content: flex-start; border-radius: 14px;
  text-align: left; padding-left: 16px; }
[class*="st-key-stage_"] .stButton > button > div { justify-content: flex-start; width: 100%; }
[class*="st-key-stage_"] { margin-bottom: -6px; }

/* Phones */
@media (max-width: 760px) {
  .ds-hero-art { display: none; }
  .ds-home-hero h1 { font-size: 1.75rem; }
  .ds-hello { font-size: 1.1rem; }
  .block-container { padding-top: 3.4rem; }
}
</style>
""", unsafe_allow_html=True)

# Pictures drawn in code (no image files needed)
TOOTH_PATH = ("M60 40 C40 40 30 62 34 86 C38 110 48 122 52 150 C55 174 70 176 74 156 "
              "C78 136 84 122 100 122 C116 122 122 136 126 156 C130 176 145 174 148 150 "
              "C152 122 162 110 166 86 C170 62 160 40 140 40 C125 40 115 50 100 50 "
              "C85 50 75 40 60 40 Z")
LOGO_SVG = f'<svg viewBox="20 30 160 160"><path d="{TOOTH_PATH}" fill="#0E8F7E"/>' \
           '<path d="M70 70 C80 64 90 74 100 74 C110 74 120 64 130 70" stroke="#FFFFFF" ' \
           'stroke-width="9" fill="none" stroke-linecap="round"/></svg>'
TOOTH_SVG = f"""<svg viewBox="0 0 220 200">
<defs><linearGradient id="tg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#DCEFEC"/></linearGradient></defs>
<g transform="translate(10,4)">
<ellipse cx="100" cy="118" rx="94" ry="26" fill="none" stroke="#2BB39F" stroke-width="8"
 transform="rotate(-16 100 118)" opacity="0.35"/>
<path d="{TOOTH_PATH}" fill="url(#tg)" stroke="#CBE6E1" stroke-width="3"/>
<path d="M66 58 C72 52 82 54 86 60" stroke="#FFFFFF" stroke-width="6" fill="none" stroke-linecap="round"/>
<path d="M14 132 A94 26 -16 0 0 186 104" fill="none" stroke="#2BB39F" stroke-width="8"
 transform="rotate(-16 100 118)" opacity="0.9"/>
<path d="M178 30 l4 10 10 4 -10 4 -4 10 -4 -10 -10 -4 10 -4z" fill="#2BB39F"/>
<path d="M22 70 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" fill="#2BB39F"/>
</g></svg>"""

# Line icons, drawn in code so every phone shows the same picture
# (emojis look different on every phone). Each is a 24x24 outline.
ICON_PATHS = {
    "camera": '<path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/>'
              '<circle cx="12" cy="13" r="3.5"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
    "shield": '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "tooth": '<path d="M7 3c-2 0-3.5 1.7-3.5 4.2 0 2.6 1.4 3.6 1.9 6.3.4 2.3.8 6.5 2.3 6.5 1.6 0 '
             '1.4-4.6 3.3-4.6s1.7 4.6 3.3 4.6c1.5 0 1.9-4.2 2.3-6.5.5-2.7 1.9-3.7 1.9-6.3C18.5 '
             '4.7 17 3 15 3c-1.6 0-2.4 1-4 1S8.6 3 7 3z"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "bulb": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-.1'
            'c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>',
    "heart": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    "sparkle": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
    "brush": '<path d="M3 21l10-10"/><path d="M12 4h8v6h-8z"/><path d="M14 4V2M18 4V2"/>',
    "floss": '<path d="M6 3v18M18 3v18"/><path d="M6 8c4 2 8 2 12 0M6 16c4-2 8-2 12 0"/>',
    "candy": '<circle cx="12" cy="12" r="4"/><path d="M8.6 9.4L4 6l1.2-2 4.2 3.3M15.4 14.6L20 18l-1.2 2-4.2-3.3"/>',
    "clipboard": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1M9 13l2 2 4-4"/>',
    "alert": '<path d="M12 3l9.5 17h-19z"/><path d="M12 10v4M12 17.5v.01"/>',
    "speaker": '<path d="M4 9h4l5-4v14l-5-4H4z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>',
    "flag": '<path d="M5 21V4h11l-2 4 2 4H5"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>',
}


def icon(name, size=22, color="#0E7A6C"):
    """Return one line icon as SVG text, ready to put inside st.markdown HTML."""
    return (f'<svg class="ds-svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            f'{ICON_PATHS[name]}</svg>')


# 1. Simple password gate, so strangers can't use your Sarvam credits
if "ok" not in st.session_state:
    st.session_state.ok = False

if not st.session_state.ok:
    st.title("DentSpeak")
    pw = st.text_input("Enter access code", type="password")
    if st.button("Enter", use_container_width=True):
        if pw == st.secrets["APP_PASSWORD"]:
            st.session_state.ok = True
            st.rerun()
        else:
            st.error("Wrong code.")
    st.stop()

# 2. Connect to Sarvam
client = SarvamAI(api_subscription_key=st.secrets["SARVAM_API_KEY"])

LANGS = {"Bengali": "bn-IN", "Tamil": "ta-IN", "Hindi": "hi-IN", "English": "en-IN"}

SAMPLE = """Tooth 36: deep caries, close to pulp. Root canal treatment advised.
Tooth 48: impacted wisdom tooth. Extraction recommended.
Generalised gingivitis. Scaling advised. Review in 6 months."""

# 3. Two modes, each with its own instructions
PROMPTS = {
    "Dental report": """You explain dental reports to patients with no medical knowledge.
Write in simple {lang}.
Rules:
- Start with the most important problem and the main recommendation.
- Mention EVERY finding in the report. Do not skip any.
- Keep every recommendation, especially anything about further tests or implants.
- Keep severity exactly: if the report says "severe", say severe. Never say minor or slight unless the report does.
- If the report says "probably" or "possibly", keep that uncertainty.
- Use the tooth locations exactly as given in [brackets]. Never guess a location.
- Do not add advice that is not in the report.
- Use one short line per finding.
- EXPLAIN, do not translate. Use everyday words only.
- Never use technical terms. Use these exact plain meanings:
  radiolucency = an area where the bone looks thin or missing on the scan
  periapical lesion / granuloma = a small sac of swollen tissue at the root tip
  radicular cyst = a fluid-filled sac left behind by an old tooth root
  odontogenic keratocyst = another, rarer type of jaw cyst
  chronic apical periodontitis = long-term inflammation at the root tip
  PDL widening = the space around the root has become slightly wider
  underfilled root canal = the root canal filling does not reach the end of the root
  crown missing = the top part of the tooth is gone, but the root is still in the bone
  edentulous = where a tooth is missing
  IANC = the main nerve in the lower jaw
  periodontal bone loss = the bone holding the tooth has worn away
  no expansion or erosion of cortical plates = the outer wall of the jaw bone is not swollen or broken
  heavily restored = has many large fillings
  endodontically treated = has had root canal treatment
- Never say "infection" unless the report uses that word.
- Skip lines that only say something is "not in the field of view".
- Replace each tooth code with its plain location. Do not show codes or brackets.
- Do not mention age or gender.
- Always keep every size in mm exactly as written.
- If the report says something does NOT touch the nerve, always say so.
- If the report says "no swelling" or "no damage" of bone, always say so.
- Never say a tooth is missing if only its crown is missing.
- Keep "?" findings as uncertain: say "possibly".
- One short sentence per finding.
End with the report's main recommendation, then: book a visit with your dentist.""",
}
# Visit stages checked by the Prosthodontics department (Dec 2026).
# Written for BEFORE the visit: what will happen, why, and what comes next.
_DENTURE = [
    ("First impression",
     "We will take a first mould of your jaws.",
     "We will use it to make a special tray that fits your mouth exactly.",
     "A more accurate model of your jaws, made using the special tray."),
    ("Final impression",
     "We will take a detailed mould of your gums.",
     "This makes sure your denture fits tightly and does not slip.",
     "We will record how your jaws close together."),
    ("Jaw relation",
     "We will record how your upper and lower jaws meet.",
     "This sets the right bite height so you can chew and speak comfortably.",
     "You will try a model denture with the teeth placed in wax."),
    ("Try-in",
     "You will try a model version of your denture. If you are not happy with it, the try-in can be repeated.",
     "We check the look, bite and speech before making the final denture. Tell us anything you want changed. Once you confirm, the look and bite cannot be changed later.",
     "If you are happy with the try-in, you will receive your final denture. If not, you will have another try-in."),
    ("Insertion",
     "You will receive your new denture.",
     "Your mouth needs time to get used to it. You may get some soreness and extra saliva. This is normal.",
     "A review visit to fix any sore spots is necessary. Please do not skip it."),
    ("Review",
     "We will check your denture and adjust it based on your complaints.",
     "Small adjustments remove sore spots and improve comfort.",
     "Come back if any area stays painful. Speak to your dentist about any discomfort."),
]

TREATMENTS = {
    "Complete denture": _DENTURE,
    "Removable partial denture": _DENTURE,
    "Implant": [
        ("Surgery",
         "The implant will be placed in your jawbone.",
         "It acts like a new tooth root.",
         "A healing period of 3 to 6 months is needed while the bone grows around the implant. Keep your mouth clean and look after your general health."),
        ("Second stage",
         "The top of the implant will be opened up in your mouth.",
         "This lets your gums shape themselves around the implant.",
         "Once your gums have healed around the implant, we will take measurements of your mouth."),
        ("Implant impression",
         "We will measure the position of your implant using a mould.",
         "This records exactly where your implant sits.",
         "We will check that this mould and model are correct."),
        ("Position check (jig try-in)",
         "We will check the implant position recorded at the last visit.",
         "This makes sure your final crown fits precisely.",
         "If the position is correct, we move to the next step. If not, we will take the mould again and repeat this check."),
        ("Jaw relation (several missing teeth)",
         "If several teeth are missing, we will record how your upper and lower jaws meet.",
         "This sets the right bite height so you can chew and speak comfortably.",
         "You will try a model denture with the teeth placed in wax."),
        ("Try-in (several missing teeth)",
         "If several teeth are missing, you will try a model version of your denture. If you are not happy with it, the try-in can be repeated.",
         "We check the look, bite and speech before making the final one. Tell us anything you want changed. Once you confirm, the look and bite cannot be changed later.",
         "If you are happy with the try-in, you will be shown the metal frame of your denture. If not, you will have another try-in."),
        ("Metal try-in",
         "We will check the final fit of your new teeth.",
         "This prevents a poor fit and extra force on your implant.",
         "We will give you your final crown or denture."),
        ("Final crown or denture",
         "Your new crown or denture will be fixed on the implant.",
         "You will get back the look and use of your teeth.",
         "Keep it clean and come for regular check-ups."),
    ],
    "Fixed bridge": [
        ("Tooth preparation",
         "We will shape the teeth on both sides of the gap and fit a temporary bridge.",
         "These teeth will hold your temporary bridge. The measurements help us make your bridge outside your mouth.",
         "Avoid sticky food on the temporary bridge. We may record your bite if needed."),
        ("Jaw relation (if needed)",
         "We will record how your upper and lower jaws meet.",
         "This sets the right bite height so you can chew and speak comfortably.",
         "You will try the model teeth before the final bridge is made."),
        ("Try-in",
         "We will check the fit and choose the tooth colour.",
         "This makes sure the bridge fits well and matches your teeth.",
         "Your final bridge will be fixed."),
        ("Cementation",
         "Your bridge will be fixed in place.",
         "It replaces your missing tooth.",
         "Clean under the bridge daily with a floss threader."),
    ],
}


# 4a. Remove HTML tags from the photo text so people can read it
def clean(text):
    text = re.sub(r"</(td|th)>", " ", text)
    text = re.sub(r"<br\s*/?>|</(tr|p|div|li|h\d)>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    lines = [l.strip() for l in text.splitlines()]
    return "\n".join(l for l in lines if l)


# 4b. Tooth numbering: adult and child, Palmer and FDI

QUAD = {"UR": "upper right", "UL": "upper left",
        "LL": "lower left", "LR": "lower right"}

# ---------- ADULT (permanent teeth) ----------
ADULT_TEETH = {
    "1": "central front tooth",
    "2": "side front tooth",
    "3": "canine (eye tooth)",
    "4": "first premolar",
    "5": "second premolar",
    "6": "first molar (back tooth)",
    "7": "second molar (back tooth)",
    "8": "wisdom tooth (the last tooth at the back)",
}
FDI_ADULT_QUAD = {"1": "upper right", "2": "upper left",
                  "3": "lower left", "4": "lower right"}

# ---------- CHILD (milk teeth) ----------
CHILD_TEETH = {
    "A": "central front milk tooth",
    "B": "side front milk tooth",
    "C": "milk canine",
    "D": "first milk molar (back milk tooth)",
    "E": "second milk molar (back milk tooth)",
}
FDI_CHILD_QUAD = {"5": "upper right", "6": "upper left",
                  "7": "lower left", "8": "lower right"}
FDI_CHILD_TEETH = {"1": CHILD_TEETH["A"], "2": CHILD_TEETH["B"],
                   "3": CHILD_TEETH["C"], "4": CHILD_TEETH["D"],
                   "5": CHILD_TEETH["E"]}


# ---------- Palmer style (LL5, LLD) ----------
def _palmer(text, teeth, chars):
    # "LL5, 6" -> "LL5, LL6"
    def expand(m):
        items = re.findall(f"[{chars}]", m.group(2) + m.group(3))
        return ", ".join(m.group(1) + i for i in items)
    text = re.sub(rf"\b(UR|UL|LL|LR)([{chars}])((?:\s*,\s*[{chars}]\b)+)",
                  expand, text)

    def repl(m):
        return f"{m.group(0)} [{QUAD[m.group(1)]} {teeth[m.group(2)]}]"
    return re.sub(rf"\b(UR|UL|LL|LR)([{chars}])\b", repl, text)

    
# 4c. Name FDI tooth numbers like 46 -> "lower right first molar"
QUAD = {"UR": "upper right", "UL": "upper left",
        "LL": "lower left", "LR": "lower right"}
TOOTH = {"1": "central front tooth", "2": "side front tooth", "3": "canine",
         "4": "first premolar", "5": "second premolar",
         "6": "first molar", "7": "second molar",
         "8": "wisdom tooth"}

FDI_QUAD = {"1": "upper right", "2": "upper left",
            "3": "lower left", "4": "lower right"}

def fdi_name(code):
    code = str(code).strip()
    if len(code) == 2 and code[0] in FDI_QUAD and code[1] in TOOTH:
        return f"{FDI_QUAD[code[0]]} {TOOTH[code[1]]}"
    return None


# ---------- FDI style (Tooth 36, Tooth 74) ----------
def _fdi(text, quads, teeth):
    def label_num(m):
        q, t = m.group(1), m.group(2)
        if q in quads and t in teeth:
            return f"{q}{t} [{quads[q]} {teeth[t]}]"
        return m.group(0)

    def in_list(m):
        return m.group(1) + re.sub(r"\b(\d)(\d)\b", label_num, m.group(2))

    # Only numbers after "tooth", "teeth" or "#", so sizes and dates are safe
    pattern = r"(\b(?:tooth|teeth)\s*#?\s*|#\s*)(\d{2}(?:\s*(?:,|and|&)\s*\d{2})*)"
    return re.sub(pattern, in_list, text, flags=re.I)


# ---------- Use these in your code ----------
def label_adult(text):
    text = _palmer(text, ADULT_TEETH, "1-8")
    return _fdi(text, FDI_ADULT_QUAD, ADULT_TEETH)


def label_child(text):
    text = _palmer(text, CHILD_TEETH, "A-E")
    return _fdi(text, FDI_CHILD_QUAD, FDI_CHILD_TEETH)


def label_teeth(text):
    # Adult and child codes never overlap, so running both is safe
    return label_child(label_adult(text))

# 4c. Read text from a typed PDF directly (no AI, same result every time)
def read_pdf(file):
    with pdfplumber.open(io.BytesIO(file.getvalue())) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


# 4. Read text from a photo (Sarvam Document Intelligence)
def read_document(photo):
    ext = os.path.splitext(photo.name)[1].lower() or ".jpg"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "upload" + ext)
        with open(path, "wb") as f:
            f.write(photo.getvalue())

        job = client.document_intelligence.create_job(language="en-IN", output_format="md")
        job.upload_file(path)
        job.start()
        job.wait_until_complete(timeout=120)
        out = job.download_output(os.path.join(tmp, "result"))

        with open(out, "rb") as f:
            data = f.read()

    # The result can come back as a ZIP. If so, pull the text file out of it.
    if data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            texts = [z.read(n).decode("utf-8", "ignore")
                     for n in z.namelist() if n.endswith((".md", ".txt", ".html"))]
        return "\n".join(texts)
    return data.decode("utf-8", "ignore")


# Explain the text simply (Sarvam chat model)
def explain(text, lang, mode, extra=""):
    """extra: optional added instructions, e.g. plain meanings from the glossary."""
    messages = [{"role": "system", "content": PROMPTS[mode].format(lang=lang)}]
    if extra:
        messages.append({"role": "system", "content": extra})
    messages.append({"role": "user", "content": f"Document:\n{text}"})
    response = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=messages,
        temperature=0,
        max_tokens=4000,
    )
    return response.choices[0].message.content

import json

# ---------- Glossary: dental words with plain meanings (glossary.json) ----------
# Each entry: term, meaning (plain English), ta (Tamil), bn (Bengali), section.
# To add or fix a word, edit glossary.json. No code change is needed.
GLOSSARY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "glossary.json")
GLOSSARY_LANG = {"Tamil": "ta", "Bengali": "bn"}  # languages the glossary covers


@st.cache_data
def load_glossary():
    """Read glossary.json once. Returns an empty list if the file is missing."""
    try:
        with open(GLOSSARY_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _term_variants(term):
    """Turn one glossary term into the spellings we search for in a report.
    'Tooth preparation (prep)' -> 'Tooth preparation', 'prep'
    'High point / occlusal interference' -> both halves."""
    if "e.g." in term or "…" in term or re.fullmatch(r"Tooth \d\d", term):
        return []  # examples and FDI tooth numbers are handled elsewhere
    variants = set()
    main = re.sub(r"\s*\([^)]*\)", "", term).strip()   # drop the part in brackets
    variants.add(main)
    for inside in re.findall(r"\(([^)]*)\)", term):    # short forms in brackets, like (prep)
        if re.fullmatch(r"[A-Za-z][A-Za-z\-]{1,10}", inside) and inside.lower() not in {"low", "bridge"}:
            variants.add(inside)
    if " / " in main:                                   # 'A / B' -> also 'A' and 'B'
        for part in main.split(" / "):
            part = part.strip()
            if len(part.split()) >= 2 or part.isupper():
                variants.add(part)
    return [v for v in variants if len(v) >= 2]


def _variant_pattern(v):
    """Short capital forms (OD, PA, LA) must match exactly; other words ignore case."""
    exact_case = v.upper() == v or (len(v) <= 4 and any(c.isupper() for c in v))
    plural = "" if exact_case else r"(?:e?s)?"  # also find "implants", "crowns"
    pat = r"(?<![A-Za-z0-9])" + re.escape(v).replace(r"\ ", r"\s+") + plural + r"(?![A-Za-z0-9])"
    return re.compile(pat, 0 if exact_case else re.IGNORECASE)


@st.cache_data
def _glossary_patterns():
    """Prepare all search patterns once (longest terms first)."""
    out = []
    for n, entry in enumerate(load_glossary()):
        if entry["term"].strip().lower() == entry["meaning"].strip().lower():
            continue  # e.g. 'Pain = Pain': nothing to explain
        for v in _term_variants(entry["term"]):
            out.append((n, v))
    out.sort(key=lambda x: -len(x[1]))
    return [(n, v, _variant_pattern(v)) for n, v in out]


def find_terms(text, limit=30):
    """Return the glossary entries that appear in this report, in reading order.
    A short word inside a longer matched term is skipped
    (e.g. 'Bridge' inside 'Maryland bridge')."""
    gloss = load_glossary()
    taken, hits = [], {}
    for n, v, pat in _glossary_patterns():
        for m in pat.finditer(text):
            s, e = m.span()
            if any(s >= a and e <= b for a, b in taken):
                continue
            taken.append((s, e))
            hits.setdefault(n, s)
    order = sorted(hits, key=hits.get)[:limit]
    return [gloss[n] for n in order]


def glossary_note(terms):
    """Extra instructions for the AI: plain meanings of the terms in this report."""
    if not terms:
        return ""
    lines = [f"- {t['term']} = {t['meaning']}" for t in terms]
    return ("Plain meanings for words in this report. When a word below "
            "appears, explain it using this meaning and do not repeat the technical word:\n"
            + "\n".join(lines))


def local_word(entry, lang):
    """The patient's word for a glossary term in their language ('' if not covered)."""
    code = GLOSSARY_LANG.get(lang)
    return entry.get(code, "") if code else ""


EXTRACT_PROMPT = """Read this dental treatment plan. Return ONLY valid JSON, nothing else:
{"treatment": "...",
 "teeth": ["36", "35"],
 "visits": ["visit 1 name", "visit 2 name"],
 "advice": ["...", "..."]}
 For "treatment", choose EXACTLY one of:
"Complete denture", "Implant", "Fixed bridge", "Removable partial denture",
"Crown", "Immediate denture", "Other".
Copy only what is written. Keep the visit order. Do not add anything.
If something is not written, use an empty list."""

def extract_plan(text):
    response = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[{"role": "system", "content": EXTRACT_PROMPT},
                  {"role": "user", "content": text}],
        temperature=0,
        max_tokens=1000,
    )
    raw = response.choices[0].message.content.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


KEYWORDS = {
    "Complete denture": ["complete denture", "edentulous", "cd "],
    "Implant": ["implant"],
    "Fixed bridge": ["fixed partial denture", "fpd", "bridge"],
    "Removable partial denture": ["removable partial", "rpd", "cast partial", "kennedy"],
    "Crown": ["crown", "post and core"],
    "Immediate denture": ["immediate denture"],
}


def detect_treatment(text):
    t = text.lower()
    found = [name for name, words in KEYWORDS.items()
             if any(w in t for w in words)]
    return found


# Check that key details were not dropped
def check_details(report, english):
    missing = []
    for mm in re.findall(r"\d+(?:\.\d+)?\s*mm", report):
        number = mm.replace("mm", "").strip()
        if number not in english:
            missing.append(mm)
    if "not involving" in report.lower() and "nerve" not in english.lower():
        missing.append("nerve not involved")
    if "crowns missing" in report.lower() and "root" not in english.lower():
        missing.append("crown vs tooth")
    return missing


# 5b. Translate the English explanation (Sarvam Translate)
# Sarvam Translate accepts max 2000 characters per call, so send it in pieces.
def translate(text, lang_code):
    if lang_code == "en-IN":
        return text

    # Group lines into chunks under 1800 characters (safe margin)
    chunks, current = [], ""
    for line in text.splitlines():
        if len(current) + len(line) + 1 > 800:
            chunks.append(current)
            current = ""
        current += line + "\n"
    if current.strip():
        chunks.append(current)

    translated = []
    for chunk in chunks:
        if not chunk.strip():
            continue
        response = client.text.translate(
            input=chunk,
            source_language_code="en-IN",
            target_language_code=lang_code,
            model="sarvam-translate:v1",
        )
        translated.append(response.translated_text)
    return "\n".join(translated)

# 5c. Fix known wrong words after translation
# Order matters: longer phrases first, and "premolar" before "molar".
FIXES = {
    "bn-IN": {
        # wisdom tooth: seen wrong in tests
        "wisdom দাঁত": "আক্কেল দাঁত",
        "আকৃতির দাঁত": "আক্কেল দাঁত",
        "প্রজ্ঞাপূর্ণ দাঁত": "আক্কেল দাঁত",
        # cyst became abscess in one test
        "ফোঁড়া": "সিস্ট",
        # English words left untranslated
        "premolar": "প্রিমোলার",
        "molar": "মোলার",
        "missing": "নেই",
        "wisdom": "আক্কেল",
    },
    "ta-IN": {
        # NOT TESTED YET: ma'am must check every line
        "wisdom பல்": "ஞானப் பல்",
        "premolar": "முன்கடைவாய்ப் பல்",
        "molar": "கடைவாய்ப் பல்",
        "missing": "இல்லை",
        "wisdom": "ஞானப்",
    },
}

def fix_words(text, lang_code):
    for wrong, right in FIXES.get(lang_code, {}).items():
        text = text.replace(wrong, right)
    return text


# 6. Turn the explanation into speech (Bulbul)

# Cut long text into pieces under 1000 characters
def split_for_tts(text, limit=1000):
    sentences = re.split(r"(?<=[।.!?\n])\s*", text)
    chunks, cur = [], ""
    for s in sentences:
        if not s.strip():
            continue
        if cur and len(cur) + len(s) > limit:
            chunks.append(cur)
            cur = ""
        cur += s + " "
    if cur.strip():
        chunks.append(cur)
    return chunks


# Glue the audio pieces into one file
def join_wavs(pieces):
    out = io.BytesIO()
    with wave.open(io.BytesIO(pieces[0])) as w:
        params = w.getparams()
    with wave.open(out, "wb") as o:
        o.setparams(params)
        for p in pieces:
            with wave.open(io.BytesIO(p)) as w:
                o.writeframes(w.readframes(w.getnframes()))
    return out.getvalue()


# Make audio for each piece, then join
def speak(text, lang_code):
    pieces = []
    for chunk in split_for_tts(text):
        r = client.text_to_speech.convert(
            text=chunk,
            language_code=lang_code,
            model="bulbul:v3",
            speaker="shubh",
        )
        for a in r.audios:
            pieces.append(base64.b64decode(a))
    return join_wavs(pieces)


# 7. The page: a sidebar menu and one function per page
PAGES = ["Home", "My Reports", "My Treatment Plan", "Dental Knowledge", "Settings"]
# Material icons are Streamlit's built-in line icons (used in menus and buttons)
MENU_ICONS = {"Home": "home", "My Reports": "description", "My Treatment Plan": "event_note",
              "Dental Knowledge": "menu_book", "Settings": "settings"}

# Plain names for treatments, so patients recognise them
PLAIN = {
    "Complete denture": "Full set of false teeth (complete denture)",
    "Removable partial denture": "Removable false teeth for a few gaps (partial denture)",
    "Implant": "Screw-fixed new tooth (implant)",
    "Fixed bridge": "Fixed false tooth (bridge)",
}

# This app only has one explain mode now, so we use it everywhere
MODE = list(PROMPTS.keys())[0]

if "nav" not in st.session_state:
    st.session_state.nav = "Home"

# Streamlit forgets a box's value when you leave its page. Copying the value
# into itself every run keeps it, so the report text survives page changes.
for _k in ("text", "user_name", "lang", "treat_choice"):
    if _k in st.session_state:
        st.session_state[_k] = st.session_state[_k]


def go(page):
    """Button helper: jump to another page."""
    st.session_state.nav = page


def use_sample():
    """Fill the text box with a made-up sample report (for demos)."""
    st.session_state.text = SAMPLE
    st.session_state.pop("report_result", None)


# ---------- Sidebar (on phones it folds away; Home buttons do the same job) ----------
with st.sidebar:
    st.markdown(f'<div class="ds-logo">{LOGO_SVG}<div><b>DentSpeak</b>'
                '<span>See. Understand. Care.</span></div></div>', unsafe_allow_html=True)
    st.radio("Menu", PAGES, key="nav", label_visibility="collapsed",
             format_func=lambda p: f":material/{MENU_ICONS[p]}: {p}")
    st.markdown(f'<div class="ds-side-card">{icon("heart", 26)}<br>Better Oral Health,<br>'
                'A Healthier You</div>', unsafe_allow_html=True)


# ---------- Small helpers used by many pages ----------
def top_bar(show_back=True):
    """Top row of every page: a Home button (not on Home) and the language picker."""
    left, right = st.columns([3, 2])
    if show_back:
        left.button("Home", icon=":material/arrow_back:", type="tertiary", on_click=go, args=("Home",))
    right.selectbox("Language", list(LANGS.keys()), key="lang",
                    label_visibility="collapsed", format_func=lambda l: f"Language: {l}")
    return st.session_state.lang


def title(main, sub):
    st.markdown(f'<div class="ds-page-title">{main}</div><div class="ds-page-sub">{sub}</div>',
                unsafe_allow_html=True)


def friendly_error(e):
    """Turn a long technical error into one short sentence for the screen."""
    msg = str(e).lower()
    if "insufficient_quota" in msg or "no credits" in msg or "status_code: 402" in msg:
        return ("DentSpeak has run out of AI credits, so it cannot read or speak right now. "
                "Please tell the DentSpeak team (the Sarvam account needs a top-up).")
    if "status_code: 429" in msg or "rate limit" in msg:
        return "DentSpeak is busy right now. Please wait a minute and try again."
    if "status_code: 401" in msg or "status_code: 403" in msg:
        return "DentSpeak cannot connect to its AI service (the access key is not working). Please tell the DentSpeak team."
    if "timeout" in msg or "timed out" in msg or "connection" in msg:
        return "The internet connection is slow. Please try again."
    return "Something went wrong. Please try again."


def show_steps(box, steps, current):
    """Draw 'Reading ✓ → Explaining… → Making voice' in a placeholder box.
    Steps before `current` get a tick, the current one is highlighted."""
    parts = []
    for n, s in enumerate(steps):
        if n < current:
            parts.append(f'<span class="ds-step done">{s} ✓</span>')
        elif n == current:
            parts.append(f'<span class="ds-step now">{s}…</span>')
        else:
            parts.append(f'<span class="ds-step">{s}</span>')
    box.markdown('<div class="ds-steps">' + '<span class="ds-arrow">→</span>'.join(parts) + '</div>',
                 unsafe_allow_html=True)


# Words for "upper/lower left/right" so we can make tooth locations bold.
# English is certain; Bengali and Tamil are best guesses (check with ma'am).
LOCATION_PATTERNS = [
    r"(?:upper|lower)\s+(?:left|right)(?:\s+[a-z\-]+){0,3}?\s+(?:tooth|teeth|molar|premolar|canine|incisor)",
    r"(?:upper|lower)\s+(?:left|right)",
    r"(?:নিচের|নীচের|উপরের)\s+(?:বাম|বাঁ|ডান)(?:\s+দিকের)?",
    r"(?:கீழ்|மேல்)\s*(?:இடது|வலது)",
    r"(?:निचले|ऊपरी|नीचे|ऊपर)\s+(?:बाएं|दाएं|बाईं|दाईं)",
]


def bold_locations(line):
    """Make tooth locations bold inside one line of the explanation."""
    safe = html.escape(line)
    for pat in LOCATION_PATTERNS:
        safe = re.sub(pat, lambda m: f"<b>{m.group(0)}</b>", safe, flags=re.IGNORECASE)
    return safe


def split_findings(text):
    """Cut the explanation into short pieces: one card per line or sentence."""
    lines = [l.strip(" -•*") for l in text.splitlines() if l.strip(" -•*")]
    if len(lines) <= 1:  # one long paragraph: cut it into sentences instead
        lines = [s.strip() for s in re.split(r"(?<=[.।!?])\s+", text) if s.strip()]
    return lines


def show_terms(terms):
    """List the dental words found, with plain meaning and the patient's own word."""
    if not terms:
        return
    lang = st.session_state.get("lang")
    with st.expander(f"Dental words in your report ({len(terms)})"):
        for t in terms:
            local = local_word(t, lang)
            st.markdown(f'<div class="ds-word"><b>{html.escape(t["term"])}</b>'
                        + (f'<span class="ds-local">{html.escape(local)}</span>' if local else "")
                        + f'<div>{html.escape(t["meaning"])}</div></div>', unsafe_allow_html=True)


def show_result(audio, explanation, english=None, problems=None, terms=None):
    """Show the answer: big Listen player first, then cards, then the main advice."""
    st.markdown(f'<div class="ds-listen-title">{icon("speaker", 26)} Listen</div>',
                unsafe_allow_html=True)
    if audio:
        st.audio(audio, format="audio/wav")
    else:
        st.caption("Voice is not available right now. Please read the explanation below.")

    pieces = split_findings(explanation)
    main_advice = pieces[-1] if len(pieces) > 1 else None
    for piece in (pieces[:-1] if main_advice else pieces):
        st.markdown(f'<div class="ds-find">{bold_locations(piece)}</div>', unsafe_allow_html=True)
    if main_advice:
        st.markdown(f'<div class="ds-reco"><div class="ds-reco-label">{icon("flag", 18)} What to do next</div>'
                    f'{bold_locations(main_advice)}</div>', unsafe_allow_html=True)

    show_terms(terms)
    if problems:
        st.warning(f"For your dentist: please check these details: {', '.join(problems)}")
    if english and st.session_state.get("lang") != "English":
        with st.expander("English version (for doctors to check)"):
            st.write(english)


# ---------- Pages ----------
def page_home():
    top_bar(show_back=False)
    name = html.escape(st.session_state.get("user_name") or "there")
    st.markdown(f"""
<div class="ds-home-hero">
  <div>
    <div class="ds-hello">Hello {name}</div>
    <h1>Let's take care of your <span class="ds-green">smile</span>, together.</h1>
    <p>Upload a photo of your dental report and hear it explained in your language.</p>
  </div>
  <div class="ds-hero-art">{TOOTH_SVG}</div>
</div>""", unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    c1.button("Upload Photo", icon=":material/upload:", type="primary",
              use_container_width=True, on_click=go, args=("My Reports",))
    c2.button("My treatment plan", icon=":material/event_note:", use_container_width=True,
              on_click=go, args=("My Treatment Plan",))
    c3.button("Dental tips", icon=":material/menu_book:", use_container_width=True,
              on_click=go, args=("Dental Knowledge",))

    st.markdown(f"""
<div class="ds-intel">
  <h3>{icon("sparkle")} DentSpeak Intelligence</h3>
  <p>Not a diagnosis. A clear explanation of what your dentist wrote, in your language.</p>
  <div class="ds-feats">
    <div class="ds-feat"><span class="ds-ic">{icon("tooth")}</span><div><b>Reads your report</b>
      <small>Photo, PDF or typed text</small></div></div>
    <div class="ds-feat"><span class="ds-ic">{icon("chat")}</span><div><b>Explains it simply</b>
      <small>Tamil · Hindi · Bengali, with voice</small></div></div>
    <div class="ds-feat"><span class="ds-ic">{icon("shield")}</span><div><b>Guides each visit</b>
      <small>Treatment steps checked by dentists</small></div></div>
  </div>
</div>""", unsafe_allow_html=True)

    st.markdown("### Your Dental Journey")
    cards = []
    if st.session_state.get("home_treat"):
        cards.append(("tooth", "Your treatment", st.session_state.home_treat))
    if st.session_state.get("home_stage"):
        cards.append(("calendar", "Your next visit", st.session_state.home_stage))
    cards.append(("bulb", "Quick tip", "Brush for 2 minutes, twice a day"))

    cols = st.columns(len(cards) + (1 if len(cards) == 1 else 0))
    for col, (ic, label, value) in zip(cols, cards):
        col.markdown(f'<div class="ds-card ds-stat"><span class="ds-ic">{icon(ic)}</span><div>'
                     f'<div class="ds-stat-label">{label}</div>'
                     f'<div class="ds-stat-value">{html.escape(value)}</div></div></div>',
                     unsafe_allow_html=True)
    if len(cards) == 1:  # no treatment set yet: invite the patient to add one
        with cols[1]:
            st.markdown(f'<div class="ds-card ds-stat"><span class="ds-ic">{icon("calendar")}</span><div>'
                        f'<div class="ds-stat-label">Your next visit</div>'
                        f'<div class="ds-stat-value">Add your treatment to see it here</div></div></div>',
                        unsafe_allow_html=True)
            st.button("Add your treatment", icon=":material/arrow_forward:", type="tertiary",
                      on_click=go, args=("My Treatment Plan",))


def page_reports():
    lang = top_bar()
    title("My Reports", "Upload a photo of your dental report. Then tap Explain to hear it in your language.")

    if "text" not in st.session_state:
        st.session_state.text = ""  # start empty: never show a fake report as if it were theirs

    has_text = bool(st.session_state.text.strip())
    if not has_text:
        st.markdown(f'<div class="ds-empty">{icon("camera", 44)}<b>No report yet</b>'
                    'Tap Upload below and choose a photo or PDF of your report.</div>',
                    unsafe_allow_html=True)

    photo = st.file_uploader("Upload Photo of your report (or PDF)", type=["png", "jpg", "jpeg", "pdf"])

    if photo and st.button("Read my report", icon=":material/document_scanner:",
                           type="primary" if not has_text else "secondary", use_container_width=True):
        steps = st.empty()
        show_steps(steps, ["Reading", "Explaining", "Making voice"], 0)
        try:
            if photo.type == "application/pdf":
                pdf_text = read_pdf(photo)
                if pdf_text.strip():
                    st.session_state.text = pdf_text
                else:
                    # Scanned PDF with no text inside, so use AI reading instead
                    st.session_state.text = clean(read_document(photo))
            else:
                st.session_state.text = clean(read_document(photo))
            st.session_state.pop("report_result", None)
            steps.empty()
            st.rerun()
        except Exception as e:
            steps.empty()
            st.error(friendly_error(e) if "status_code" in str(e) else "Could not read the file. Please try a clearer photo.")

    if not has_text:
        st.button("Try with a sample report (demo)", type="tertiary", on_click=use_sample)
        return

    st.markdown(f'<div class="ds-ready">{icon("check")} Your report is ready</div>', unsafe_allow_html=True)

    # The doctor can see and correct what was read before explaining
    with st.expander("Check the text (for your dentist)"):
        text = st.text_area("Text that was read from the report", key="text", height=180)
    text = st.session_state.text

    if st.button("Explain and speak", icon=":material/volume_up:", type="primary", use_container_width=True):
        steps = st.empty()
        names = ["Reading", "Explaining"] + ([] if lang == "English" else ["Translating"]) + ["Making voice"]
        terms = find_terms(text)  # glossary words found in this report
        english = explanation = audio = None
        problems, problem = [], None
        try:
            show_steps(steps, names, 1)
            english = explain(label_teeth(text), "English", MODE, glossary_note(terms))
            if english:
                problems = check_details(text, english)
                explanation = english
                if lang != "English":
                    show_steps(steps, names, 2)
                    explanation = translate(english, LANGS[lang])
                show_steps(steps, names, len(names) - 1)
                audio = speak(explanation, LANGS[lang])
        except Exception as e:
            problem = e  # keep going: show whatever part worked, and the buttons below
        steps.empty()
        if not english:
            st.error(friendly_error(problem) if problem else "No explanation came back. Please try again.")
        else:
            if problem:  # explaining worked, but translating or the voice failed
                st.warning(friendly_error(problem) + " Showing the explanation"
                           + (" in English." if not explanation or explanation == english else "."))
            # Keep the answer, so it stays on screen if the page reloads
            st.session_state.report_result = dict(audio=audio, explanation=explanation or english,
                                                  english=english, problems=problems, terms=terms)

    result = st.session_state.get("report_result")
    if result:
        show_result(**result)

    # Easy jump to the treatment plan (the plan page has a button to come back)
    st.write("")
    st.button("See my treatment plan", icon=":material/event_note:", use_container_width=True,
              key="to_plan", on_click=go, args=("My Treatment Plan",))


OTHER = "Other (use the visits in my prescription)"

# One plain sentence per treatment, for patients (please ask ma'am to check these)
ABOUT = {
    "Complete denture": "A complete denture is a full set of false teeth that sits on your gums "
                        "and replaces all the teeth in one jaw. You take it out to clean it.",
    "Removable partial denture": "A partial denture is a small set of false teeth that fills a few gaps "
                                 "and holds on to your own teeth with small clips. You take it out to clean it.",
    "Implant": "An implant is a small screw placed in your jawbone that works like a tooth root, "
               "and a new tooth is fixed on top of it.",
    "Fixed bridge": "A bridge is a false tooth joined to the teeth on both sides of the gap. "
                    "It is fixed in your mouth, so you do not take it out.",
}


def guess_treatment(plan, text):
    """Pick the treatment from the prescription. Returns (treatment, words_found)."""
    guess = (plan or {}).get("treatment")
    found = detect_treatment(text) if text.strip() else []
    if guess in TREATMENTS:
        return guess, found
    for f in found:  # the AI's answer is not one we have stages for: try the keywords
        if f in TREATMENTS:
            return f, found
    if plan and plan.get("visits"):
        return OTHER, found  # unknown treatment: use the prescription's own visit list
    return None, found


# Subheadings for every visit, as on the paper ma'am checked
LABELS = ["What will happen today", "Why is this important", "What happens next"]
WORDS = ["Visit", "Your next visit", "Your treatment"]


def plan_visits(treat, plan):
    """The visits as a list of dicts: name, today, why, next. No tooth locations (ma'am's advice)."""
    if treat in TREATMENTS:  # ma'am's checked wording
        return [dict(name=n, today=t, why=w, next=x) for n, t, w, x in TREATMENTS[treat]]
    out = []
    for v in (plan or {}).get("visits", []):  # treatment we have no stages for: use the prescription
        found = find_terms(v, limit=1)
        out.append(dict(name=v, today=(found[0]["meaning"] + ".") if found else "", why="", next=""))
    return out


@st.cache_resource
def _saved():
    """One shared memory for all users: the same text in the same language is
    translated or spoken only once, so repeat explanations cost no credits."""
    return {}


def translate_many(texts, lang_code):
    """Translate many short texts at once (in parallel), reusing saved ones."""
    if lang_code == "en-IN":
        return list(texts)
    saved = _saved()
    todo = [t for t in dict.fromkeys(texts) if t and ("tr", t, lang_code) not in saved]
    if todo:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=6) as pool:
            done = list(pool.map(lambda t: fix_words(translate(t, lang_code), lang_code), todo))
        for t, d in zip(todo, done):
            saved[("tr", t, lang_code)] = d
    return [saved.get(("tr", t, lang_code), t) if t else "" for t in texts]


def speak_saved(text, lang_code):
    """Make the voice once and reuse it for the same text."""
    saved = _saved()
    key = ("tts", text, lang_code)
    if key not in saved:
        saved[key] = speak(text, lang_code)
    return saved[key]


def show_plan_result(res):
    """Every visit as a card with three subheadings; the next visit is highlighted."""
    st.markdown(f'<div class="ds-listen-title">{icon("speaker", 26)} Listen</div>', unsafe_allow_html=True)
    if res.get("audio"):
        st.audio(res["audio"], format="audio/wav")
    else:
        st.caption("Voice is not available right now. Please read the visits below.")
    L, W = res["labels"], res["words"]
    if res.get("intro"):
        st.markdown(f'<div class="ds-about">{icon("tooth")}<span><b>{html.escape(W[2])}:</b> '
                    f'{html.escape(res["intro"])}</span></div>', unsafe_allow_html=True)
    for n, v in enumerate(res["visits"]):
        is_next = n == res["current"]
        badge = f'<span class="ds-next">{html.escape(W[1])}</span>' if is_next else ""
        parts = "".join(
            f'<div class="ds-part"><div class="ds-part-h">{html.escape(L[k])}</div>'
            f'<div>{html.escape(v[f])}</div></div>'
            for k, f in enumerate(["today", "why", "next"]) if v[f])
        st.markdown(f'<div class="ds-visit{" now" if is_next else ""}">'
                    f'<div class="ds-visit-h">{html.escape(W[0])} {n + 1}: {html.escape(v["name"])} {badge}</div>'
                    f'{parts}</div>', unsafe_allow_html=True)
    show_terms(res.get("terms"))
    if st.session_state.get("lang") != "English":
        with st.expander("English version (for doctors to check)"):
            st.text(res["english"])


def start_plan():
    """Button helper: the next run reads the plan and explains it."""
    st.session_state.plan_go = True


def page_plan():
    lang = top_bar()
    if st.session_state.get("text", "").strip():
        st.button("Back to my report", icon=":material/description:", key="to_report",
                  on_click=go, args=("My Reports",))
    title("My Treatment Plan",
          "One tap: DentSpeak reads your prescription and explains every visit, in your language.")

    text = st.session_state.get("text", "")
    has_rx = bool(text.strip())
    steps = st.empty()  # progress bar for the one-click flow
    go_now = st.session_state.pop("plan_go", False)
    step_names = (["Reading your plan"] if has_rx else []) + \
                 ([] if lang == "English" else ["Translating"]) + ["Making voice"]

    # ----- Step 1 of the one click: read the prescription (only if it changed) -----
    shown_error = None  # so the same error message is not shown twice
    if go_now and has_rx and st.session_state.get("plan_text") != text:
        show_steps(steps, step_names, 0)
        try:
            st.session_state.plan = extract_plan(text)
            st.session_state.plan_text = text  # only remember it if reading worked, so a failure is retried
        except Exception as e:
            st.session_state.plan = None
            shown_error = friendly_error(e)
            st.warning(shown_error + " Choose your treatment below to continue.")
        treat, found = guess_treatment(st.session_state.plan, text)
        st.session_state.found = found
        if treat:
            st.session_state.treat_choice = treat  # pre-select it in the box below

    plan = st.session_state.get("plan")
    if not has_rx:
        st.info("No prescription yet. Upload it in My Reports, or choose your treatment below.")
        st.button("Upload Photo", icon=":material/upload:", on_click=go, args=("My Reports",))

    # ----- Your treatment (filled in automatically; the patient or dentist can change it) -----
    options = list(TREATMENTS.keys()) + ([OTHER] if plan and plan.get("visits") else [])
    if st.session_state.get("treat_choice") not in options:
        st.session_state.treat_choice = options[0]
    treat = st.selectbox("Your treatment", options, key="treat_choice",
                         format_func=lambda k: PLAIN.get(k, k))
    if treat in ABOUT:
        st.markdown(f'<div class="ds-about">{icon("bulb")}<span>{ABOUT[treat]}</span></div>',
                    unsafe_allow_html=True)
    found = st.session_state.get("found", [])
    if plan and found and treat not in found and treat != OTHER:
        st.warning(f"Not sure: your prescription mentions {', '.join(found)}. "
                   "Please check the treatment above.")

    # ----- The visits, as a timeline (tap your next visit) -----
    i = 0
    if treat in TREATMENTS:
        stages = TREATMENTS[treat]
        visit_idx = st.session_state.setdefault("visit_idx", {})
        i = min(visit_idx.get(treat, 0), len(stages) - 1)

        def pick(n):
            st.session_state.visit_idx[treat] = n

        st.caption("Tap your next visit. Visits before it get a tick.")
        css = []
        for n, (stage_name, *_rest) in enumerate(stages):
            if n < i:
                ic, rule = ":material/check_circle:", "background:#F0FAF8; color:#0E6F62; border-color:#BFE3DD;"
            elif n == i:
                ic, rule = ":material/radio_button_checked:", "background:#0E7A6C; color:#FFFFFF; border:none; font-weight:600;"
            else:
                ic, rule = ":material/radio_button_unchecked:", "background:#FFFFFF; color:#5E7774; border:1.5px dashed #D3E3E1;"
            css.append(f'.st-key-stage_{n} .stButton > button {{ {rule} }}')
            st.button(f"{n + 1}. {stage_name}", key=f"stage_{n}", icon=ic,
                      use_container_width=True, on_click=pick, args=(n,))
        st.markdown("<style>" + "\n".join(css) + "</style>", unsafe_allow_html=True)
        st.session_state.home_treat = PLAIN.get(treat, treat)
        st.session_state.home_stage = f"{stages[i][0]} (visit {i + 1} of {len(stages)})"
    else:
        for n, v in enumerate((plan or {}).get("visits", []), 1):
            st.markdown(f'<div class="ds-find">Visit {n}: {html.escape(v)}</div>', unsafe_allow_html=True)

    # ----- The one button -----
    st.write("")
    st.button("Explain my treatment plan", icon=":material/volume_up:", type="primary",
              use_container_width=True, on_click=start_plan)

    # ----- Step 2 of the one click: visits with subheadings, translated and spoken -----
    if go_now:
        visits = plan_visits(treat, plan)
        intro = ABOUT.get(treat, "")
        code = LANGS[lang]
        english = "\n\n".join(
            [f"Your treatment: {intro}"] +
            [f"Visit {n + 1}: {v['name']}\n" + "\n".join(
                f"{LABELS[k]}: {v[f]}" for k, f in enumerate(["today", "why", "next"]) if v[f])
             for n, v in enumerate(visits)])
        texts = LABELS + WORDS + [intro] + [v[f] for v in visits for f in ("name", "today", "why", "next")]
        out, audio, problem = texts, None, None
        n = len(step_names) - (2 if lang != "English" else 1)
        try:
            if lang != "English":
                show_steps(steps, step_names, n)
                n += 1
                out = translate_many(texts, code)
        except Exception as e:
            problem = e
        L, W, intro_t = out[:3], out[3:6], out[6]
        rest = out[7:]
        t_visits = [dict(name=rest[4 * k], today=rest[4 * k + 1], why=rest[4 * k + 2], next=rest[4 * k + 3])
                    for k in range(len(visits))]
        spoken = " ".join(
            ([f"{W[2]}: {intro_t}"] if intro_t else []) +
            [f"{W[0]} {k + 1}: {v['name']}. " + " ".join(
                f"{L[j]}: {v[f]}" for j, f in enumerate(["today", "why", "next"]) if v[f])
             for k, v in enumerate(t_visits)])
        if not problem:
            try:
                show_steps(steps, step_names, n)
                audio = speak_saved(spoken, code)
            except Exception as e:
                problem = e
        steps.empty()
        if problem:
            msg = friendly_error(problem)
            st.warning(("" if msg == shown_error else msg + " ") + "Showing the visits"
                       + (" in English." if out is texts and lang != "English" else "."))
        st.session_state.plan_result = dict(audio=audio, intro=intro_t, labels=L, words=W, visits=t_visits,
                                            current=i, english=english, terms=find_terms(english),
                                            key=(treat, i, lang))

    res = st.session_state.get("plan_result")
    if res and res.get("key") == (treat, i, lang) and "labels" in res:
        show_plan_result(res)

    if plan:
        with st.expander("What the app read from the prescription (for doctors to check)"):
            st.json({"treatment": plan.get("treatment"), "visits": plan.get("visits", [])})


def page_knowledge():
    top_bar()
    title("Dental Knowledge", "General tips. Always follow your own dentist's advice.")
    tips = [
        ("brush", "Brushing", "Brush twice a day for 2 minutes with fluoride toothpaste."),
        ("floss", "Between teeth", "Clean between your teeth once a day with floss or an interdental brush."),
        ("candy", "Sugar", "Keep sugary snacks and drinks to mealtimes."),
        ("tooth", "Dentures", "Take your denture out at night, clean it daily and keep it in water."),
        ("clipboard", "Check-ups", "See your dentist regularly, even if nothing hurts."),
        ("alert", "Get help", "See your dentist soon for swelling, bleeding that will not stop, or pain that lasts."),
    ]
    cols = st.columns(2)
    for n, (ic, head, body) in enumerate(tips):
        cols[n % 2].markdown(f'<div class="ds-card ds-stat" style="margin-bottom:14px">'
                             f'<span class="ds-ic">{icon(ic)}</span><div>'
                             f'<div class="ds-stat-value">{head}</div>'
                             f'<div class="ds-stat-label">{body}</div></div></div>',
                             unsafe_allow_html=True)
    st.divider()
    dental_dictionary()


def dental_dictionary():
    """Searchable list of all glossary words."""
    gloss = load_glossary()
    if not gloss:
        return
    lang = st.session_state.get("lang")
    st.markdown("### Dental dictionary")
    st.caption(f"{len(gloss)} words from dental reports, explained simply."
               + ("" if lang in GLOSSARY_LANG or lang == "English" else f" Words in {lang} are not added yet."))
    q = st.text_input("Search a word", placeholder="e.g. bridge, mobility, OPG", key="dict_q")
    sections = ["All"] + list(dict.fromkeys(g["section"] for g in gloss))
    sec = st.selectbox("Topic", sections, key="dict_sec")
    rows = [g for g in gloss if (sec == "All" or g["section"] == sec)
            and (not q or q.lower() in (g["term"] + " " + g["meaning"] + " "
                                        + g.get("ta", "") + " " + g.get("bn", "")).lower())]
    st.caption(f"{len(rows)} found")
    for t in rows[:40]:
        local = local_word(t, lang)
        st.markdown(f'<div class="ds-word"><b>{html.escape(t["term"])}</b>'
                    + (f'<span class="ds-local">{html.escape(local)}</span>' if local else "")
                    + f'<div>{html.escape(t["meaning"])}</div></div>', unsafe_allow_html=True)
    if len(rows) > 40:
        st.caption("Showing the first 40. Type in the search box to narrow it down.")


def page_settings():
    top_bar()
    title("Settings", "Personalise DentSpeak.")
    st.text_input("Your first name (shown on Home)", key="user_name")
    st.caption("You can change the language at the top of any page.")
    st.markdown("**About:** DentSpeak explains what your dentist wrote. It does not diagnose "
                "or suggest treatment.")


{"Home": page_home, "My Reports": page_reports, "My Treatment Plan": page_plan,
 "Dental Knowledge": page_knowledge, "Settings": page_settings}[st.session_state.nav]()

# When the patient moves to a new page, jump to the top of it
# (otherwise Streamlit keeps the old scroll position and the page opens halfway down).
if st.session_state.get("last_nav") != st.session_state.nav:
    st.session_state.last_nav = st.session_state.nav
    import streamlit.components.v1 as components
    components.html("""<script>
      const doc = window.parent.document;
      const box = doc.querySelector('[data-testid="stMain"]') || doc.querySelector('section.main');
      if (box) { box.scrollTo(0, 0); }
      window.parent.scrollTo(0, 0);
    </script>""", height=0)

st.caption("Demo only. Not medical advice. Always talk to your dentist or pharmacist.")
