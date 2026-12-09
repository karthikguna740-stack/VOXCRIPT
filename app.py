
import os
import json
import logging
import shutil
import subprocess

from pathlib import Path
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv


# =========================================================
# INITIAL STREAMLIT CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="VOXCRIPT | Voice Intelligence",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# PROJECT DIRECTORY
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=False)


# =========================================================
# CLOUD SECRETS
# =========================================================

SECRET_KEYS = [
    "GROQ_API_KEY",
    "GROQ_CHAT_MODEL",
    "GROQ_WHISPER_MODEL",
    "ADMIN_USERNAME",
    "ADMIN_PASSWORD",
    "DATABASE_PATH",
    "REPORTS_DIR",
    "KNOWLEDGE_DIR",
]

for secret_name in SECRET_KEYS:
    try:
        secret_value = st.secrets.get(secret_name)

        if secret_value is not None and str(secret_value).strip():
            os.environ[secret_name] = str(secret_value)

    except Exception:
        pass


# =========================================================
# FFMPEG DIAGNOSTIC
# =========================================================

st.write("### FFmpeg System Check")

ffmpeg_path = shutil.which("ffmpeg")
ffprobe_path = shutil.which("ffprobe")

st.write("FFmpeg path:", ffmpeg_path)
st.write("FFprobe path:", ffprobe_path)

if ffmpeg_path:
    try:
        result = subprocess.run(
            [ffmpeg_path, "-version"],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0:
            st.success("FFmpeg is installed and working.")
            st.code(result.stdout[:300])
        else:
            st.error(
                f"FFmpeg returned an error: {result.stderr[:500]}"
            )

    except Exception as error:
        st.error(f"FFmpeg check failed: {error}")

else:
    st.error("FFmpeg is NOT installed or not available in PATH.")

if ffprobe_path:
    st.success("FFprobe is installed.")
else:
    st.error("FFprobe is NOT installed or not available in PATH.")


# =========================================================
# PROJECT IMPORTS
# =========================================================

from audio_processor import (
    SUPPORTED_EXTENSIONS,
    transcribe_uploaded_recording,
)

from crew_pipeline import run_recording_crew

from report_generator import save_individual_reports

from auth import (
    setup_authentication,
    require_login,
    logout,
)

from database import (
    create_user,
    get_all_users,
    set_user_active,
    save_feedback,
    get_all_feedback,
)


# =========================================================
# CONFIGURATION
# =========================================================

def get_directory_setting(name, default):

    value = Path(os.getenv(name, str(default)))

    if not value.is_absolute():
        value = BASE_DIR / value

    return value


REPORTS_DIR = get_directory_setting(
    "REPORTS_DIR",
    BASE_DIR / "outputs"
)

KNOWLEDGE_DIR = get_directory_setting(
    "KNOWLEDGE_DIR",
    BASE_DIR / "knowledge_base"
)

HISTORY_FILE = REPORTS_DIR / "history.json"
LOG_FILE = REPORTS_DIR / "voxcript.log"

WHISPER_MODEL = os.getenv(
    "GROQ_WHISPER_MODEL",
    "whisper-large-v3-turbo"
)

CHAT_MODEL = os.getenv(
    "GROQ_CHAT_MODEL",
    "openai/gpt-oss-120b"
)

MAX_HISTORY = 20

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
    force=True
)

logger = logging.getLogger("VOXCRIPT")


# =========================================================
# NAVY BLUE AND BRIGHT BLUE THEME
# =========================================================

def apply_theme():

    st.markdown("""
    <style>

    :root {
        --bg: #071426;
        --sidebar: #09182C;
        --card: #102544;
        --blue: #3B82F6;
        --bright: #60A5FA;
        --text: #F8FAFC;
        --muted: #CBD5E1;
        --border: #29466D;
    }

    .stApp {
        background: linear-gradient(
            135deg, #071426, #0A1930 55%, #0D2040
        ) !important;
        color: #F8FAFC !important;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    html, body, [class*="css"] {
        color: #F8FAFC !important;
        font-family: "Segoe UI", Arial, sans-serif;
    }

    h1, h2, h3, h4, h5, h6 {
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }

    p, li, span, label, small {
        color: #E2E8F0;
    }

    [data-testid="stMarkdownContainer"] p {
        color: #E2E8F0 !important;
        line-height: 1.65;
    }

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: #B8C7DC !important;
    }

    /* INPUTS */

    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input,
    .stDateInput input,
    .stTimeInput input,
    div[data-baseweb="input"] input,
    div[data-baseweb="textarea"] textarea {
        background-color: #142D50 !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        caret-color: #60A5FA !important;
        border: 1.5px solid #36577F !important;
        border-radius: 10px !important;
        font-size: 15px !important;
        font-weight: 600 !important;
    }

    input::placeholder,
    textarea::placeholder {
        color: #A9BCD4 !important;
        -webkit-text-fill-color: #A9BCD4 !important;
        opacity: 1 !important;
    }

    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stMultiSelect label,
    .stNumberInput label,
    .stSlider label,
    .stRadio label,
    .stCheckbox label,
    .stFileUploader label {
        color: #F1F5F9 !important;
        font-weight: 750 !important;
    }

    /* DROPDOWNS */

    div[data-baseweb="select"] > div {
        background: #142D50 !important;
        border: 1.5px solid #36577F !important;
        border-radius: 10px !important;
    }

    div[data-baseweb="select"] *,
    div[data-baseweb="select"] input {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }

    div[data-baseweb="popover"],
    div[data-baseweb="menu"],
    ul[role="listbox"] {
        background: #102544 !important;
    }

    li[role="option"],
    div[role="option"] {
        background: #102544 !important;
        color: #FFFFFF !important;
    }

    li[role="option"]:hover,
    div[role="option"]:hover {
        background: #1D4ED8 !important;
    }

    /* FILE UPLOADER */

    [data-testid="stFileUploader"] section {
        background: #102544 !important;
        border: 1.5px dashed #60A5FA !important;
        border-radius: 14px !important;
    }

    [data-testid="stFileUploader"] section *,
    [data-testid="stFileUploader"] small {
        color: #FFFFFF !important;
    }

    /* BUTTONS */

    .stButton button,
    .stFormSubmitButton button,
    .stDownloadButton button {
        background: linear-gradient(
            110deg, #1D4ED8, #3B82F6
        ) !important;
        color: #FFFFFF !important;
        border: 1px solid #60A5FA !important;
        border-radius: 10px !important;
        font-weight: 800 !important;
        min-height: 42px;
        box-shadow: 0 4px 16px rgba(37,99,235,.2);
        transition: all .2s ease;
    }

    .stButton button *,
    .stFormSubmitButton button *,
    .stDownloadButton button * {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }

    .stButton button:hover,
    .stFormSubmitButton button:hover,
    .stDownloadButton button:hover {
        background: #1E40AF !important;
        transform: translateY(-2px);
    }

    /* SIDEBAR */

    section[data-testid="stSidebar"] {
        background: linear-gradient(
            180deg, #09182C, #102544
        ) !important;
        border-right: 1px solid #29466D;
    }

    section[data-testid="stSidebar"] * {
        color: #E2E8F0;
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4 {
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"]
    div[data-testid="stRadio"] > label {
        display: none;
    }

    section[data-testid="stSidebar"]
    div[role="radiogroup"] {
        display: flex;
        flex-direction: column;
        gap: 8px;
    }

    section[data-testid="stSidebar"]
    div[role="radiogroup"] label {
        padding: 11px 12px;
        border-radius: 10px;
        background: #142D50;
        border: 1px solid #29466D;
        cursor: pointer;
    }

    section[data-testid="stSidebar"]
    div[role="radiogroup"] label p {
        color: #E2E8F0 !important;
        font-weight: 700 !important;
    }

    section[data-testid="stSidebar"]
    div[role="radiogroup"]
    label:has(input:checked) {
        background: #1D4ED8 !important;
        border-color: #60A5FA !important;
    }

    section[data-testid="stSidebar"]
    div[role="radiogroup"]
    label:has(input:checked) p {
        color: #FFFFFF !important;
    }

    /* HEADER */

    .vox-header {
        padding: 30px;
        border-radius: 20px;
        background: linear-gradient(
            110deg, #102544, #1D4ED8 65%, #2563EB
        );
        border: 1px solid #365F99;
        box-shadow: 0 12px 32px rgba(0,0,0,.25);
        margin-bottom: 24px;
    }

    .vox-header h1,
    .vox-header p {
        color: #FFFFFF !important;
        margin: 0;
    }

    .vox-header h1 {
        font-size: 2rem;
    }

    .vox-header p {
        margin-top: 8px;
    }

    /* CARDS */

    .vox-card {
        padding: 23px;
        border-radius: 17px;
        background: #102544;
        border: 1px solid #29466D;
        box-shadow: 0 6px 22px rgba(0,0,0,.18);
        margin-bottom: 15px;
        transition: all .2s ease;
    }

    .vox-card:hover {
        transform: translateY(-3px);
        border-color: #60A5FA;
    }

    .vox-card h3 {
        color: #60A5FA !important;
    }

    .vox-card p {
        color: #CBD5E1 !important;
    }

    /* METRICS */

    [data-testid="stMetric"] {
        background: #102544 !important;
        border: 1px solid #29466D;
        border-radius: 15px;
        padding: 18px;
    }

    [data-testid="stMetricLabel"] {
        color: #CBD5E1 !important;
    }

    [data-testid="stMetricValue"] {
        color: #60A5FA !important;
        font-weight: 850 !important;
    }

    /* EXPANDERS */

    [data-testid="stExpander"] {
        background: #102544 !important;
        border: 1px solid #29466D !important;
        border-radius: 13px;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span {
        color: #FFFFFF !important;
    }

    /* TABS */

    .stTabs [data-baseweb="tab"] {
        color: #CBD5E1 !important;
        font-weight: 750 !important;
    }

    .stTabs [aria-selected="true"] {
        color: #60A5FA !important;
        border-bottom-color: #60A5FA !important;
    }

    /* ALERTS */

    div[data-testid="stAlert"] {
        background: #142D50 !important;
        border: 1px solid #365F99 !important;
        border-radius: 12px !important;
    }

    div[data-testid="stAlert"] p,
    div[data-testid="stAlert"] span {
        color: #FFFFFF !important;
    }

    /* LOADING ANIMATION */

    .vox-loader {
        display: flex;
        align-items: center;
        gap: 9px;
        padding: 14px 0;
    }

    .vox-loader span {
        width: 11px;
        height: 11px;
        border-radius: 50%;
        background: #60A5FA;
        animation: voxBounce 1s infinite ease-in-out;
    }

    .vox-loader span:nth-child(2) {
        animation-delay: .15s;
    }

    .vox-loader span:nth-child(3) {
        animation-delay: .30s;
    }

    @keyframes voxBounce {
        0%, 80%, 100% {
            transform: translateY(0);
            opacity: .45;
        }
        40% {
            transform: translateY(-10px);
            opacity: 1;
        }
    }

    .vox-pulse {
        height: 5px;
        width: 100%;
        overflow: hidden;
        background: #29466D;
        border-radius: 10px;
        margin-top: 10px;
    }

    .vox-pulse::after {
        content: "";
        display: block;
        height: 100%;
        width: 35%;
        background: linear-gradient(
            90deg, #2563EB, #60A5FA
        );
        animation: voxProgress 1.5s infinite ease-in-out;
    }

    @keyframes voxProgress {
        0% { transform: translateX(-110%); }
        100% { transform: translateX(310%); }
    }

    hr {
        border-color: #29466D !important;
    }

    [data-testid="stCheckbox"] label,
    [data-testid="stRadio"] label {
        color: #FFFFFF !important;
    }

    [data-testid="stCode"],
    pre,
    code {
        background: #09182C !important;
        color: #BFDBFE !important;
    }

    </style>
    """, unsafe_allow_html=True)


# =========================================================
# LOGGING
# =========================================================

def write_log(message, level="info"):

    if level == "error":
        logger.error(message)
    elif level == "warning":
        logger.warning(message)
    else:
        logger.info(message)


# =========================================================
# SQLITE ROW CONVERSION
# =========================================================

def row_to_dict(row):

    if isinstance(row, dict):
        return row

    if row is None:
        return {}

    try:
        return dict(row)
    except (TypeError, ValueError):
        return {}


# =========================================================
# HISTORY
# =========================================================

def load_history():

    if not HISTORY_FILE.exists():
        return []

    try:
        data = json.loads(
            HISTORY_FILE.read_text(encoding="utf-8")
        )

        return data if isinstance(data, list) else []

    except (json.JSONDecodeError, OSError) as error:

        write_log(
            f"Could not read history: {error}",
            "error"
        )

        return []


def save_history(record):

    history = load_history()
    history.insert(0, record)
    history = history[:MAX_HISTORY]

    HISTORY_FILE.write_text(
        json.dumps(
            history,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )


def get_user_history(user):

    history = load_history()

    if user.get("role") == "admin":
        return history

    user_id = user.get("id")

    return [
        item for item in history
        if item.get("user_id") == user_id
    ]


# =========================================================
# REPORT HELPERS
# =========================================================

def get_report_path(saved, report_type, file_type):

    if report_type == "original":

        keys = {
            "md": [
                "original_markdown_path",
                "markdown_path",
            ],
            "docx": [
                "original_docx_path",
                "docx_path",
            ],
        }

    else:

        keys = {
            "md": [
                "english_markdown_path",
            ],
            "docx": [
                "english_docx_path",
            ],
        }

    for key in keys[file_type]:

        value = saved.get(key)

        if value:
            path = Path(value)

            if path.is_file():
                return path

    return None


def get_report_content(report, saved, report_type):

    if report_type == "original":

        return (
            saved.get("original_markdown_content")
            or saved.get("markdown_content")
            or report.get("cleaned_transcript", "")
            or report.get("transcript", "")
        )

    return (
        saved.get("english_markdown_content")
        or report.get("english_translation", "")
    )


def show_report_downloads(saved, report_type, prefix):

    md_path = get_report_path(
        saved, report_type, "md"
    )

    docx_path = get_report_path(
        saved, report_type, "docx"
    )

    col1, col2 = st.columns(2)

    with col1:

        if md_path:

            st.download_button(
                "Download Markdown",
                data=md_path.read_bytes(),
                file_name=md_path.name,
                mime="text/markdown",
                key=f"{prefix}_{report_type}_md"
            )

    with col2:

        if docx_path:

            st.download_button(
                "Download Word Report",
                data=docx_path.read_bytes(),
                file_name=docx_path.name,
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "wordprocessingml.document"
                ),
                key=f"{prefix}_{report_type}_docx"
            )


# =========================================================
# AUDIO PROCESSING
# =========================================================

def process_audio(uploaded_file, current_user):

    st.markdown(
        f"### Processing: {uploaded_file.name}"
    )

    write_log(
        f"User {current_user.get('username')} started "
        f"processing {uploaded_file.name}"
    )

    try:

        with st.status(
            "VOXCRIPT is processing your recording...",
            expanded=True
        ) as status:

            st.markdown("""
            <div class="vox-loader">
                <span></span>
                <span></span>
                <span></span>
            </div>
            <div class="vox-pulse"></div>
            """, unsafe_allow_html=True)

            # STEP 1: TRANSCRIPTION

            st.write(
                "Step 1: Preparing audio and generating transcript..."
            )

            write_log(
                f"Starting transcription: {uploaded_file.name}"
            )

            rec_data = transcribe_uploaded_recording(
                file_bytes=uploaded_file.getvalue(),
                original_filename=uploaded_file.name,
                whisper_model=WHISPER_MODEL
            )

            transcript = rec_data.get(
                "transcript",
                rec_data.get("text", "")
            )

            detected_language = rec_data.get(
                "detected_language",
                rec_data.get("language", "Unknown")
            )

            if not isinstance(transcript, str):
                transcript = str(transcript or "")

            if not transcript.strip():
                raise ValueError(
                    "No transcript was generated."
                )

            rec_data["source_filename"] = uploaded_file.name
            rec_data["original_filename"] = uploaded_file.name
            rec_data["transcript"] = transcript
            rec_data["detected_language"] = detected_language

            st.success(
                f"Language detected: {detected_language}"
            )

            write_log(
                f"Transcription completed. Language: {detected_language}"
            )

            # STEP 2: CREWAI AND AGENTIC RAG

            st.write(
                "Step 2: Running Reviewer, Coder and Tester agents "
                "with Agentic RAG..."
            )

            write_log(
                f"Starting CrewAI report analysis: {uploaded_file.name}"
            )

            final_report = run_recording_crew(rec_data)

            # STEP 3: REPORT GENERATION

            st.write(
                "Step 3: Generating original-language and English reports..."
            )

            saved = save_individual_reports(
                final_report,
                str(REPORTS_DIR)
            )

            if not isinstance(saved, dict):
                raise ValueError(
                    "Report generator did not return a valid result."
                )

            # STEP 4: SAVE HISTORY

            original_md = get_report_path(
                saved, "original", "md"
            )

            original_docx = get_report_path(
                saved, "original", "docx"
            )

            english_md = get_report_path(
                saved, "english", "md"
            )

            english_docx = get_report_path(
                saved, "english", "docx"
            )

            history_record = {
                "filename": uploaded_file.name,
                "date": datetime.now().strftime(
                    "%d-%m-%Y %I:%M %p"
                ),
                "language": detected_language,
                "duration": rec_data.get("duration", "N/A"),
                "transcript": transcript,
                "user_id": current_user.get("id"),
                "username": current_user.get("username"),

                "original_markdown_path": (
                    str(original_md.resolve())
                    if original_md else None
                ),

                "original_docx_path": (
                    str(original_docx.resolve())
                    if original_docx else None
                ),

                "english_markdown_path": (
                    str(english_md.resolve())
                    if english_md else None
                ),

                "english_docx_path": (
                    str(english_docx.resolve())
                    if english_docx else None
                ),
            }

            save_history(history_record)

            status.update(
                label="Processing completed successfully!",
                state="complete",
                expanded=False
            )

        write_log(
            f"Processing completed: {uploaded_file.name}"
        )

        st.success(
            f"{uploaded_file.name} processed successfully!"
        )

        st.write(
            f"**Detected language:** {detected_language}"
        )

        original_content = get_report_content(
            final_report,
            saved,
            "original"
        )

        english_content = get_report_content(
            final_report,
            saved,
            "english"
        )

        original_tab, english_tab = st.tabs([
            "Original Language Report",
            "English Translated Report"
        ])

        safe_name = uploaded_file.name.replace(".", "_")

        with original_tab:

            st.subheader("Original Language Report")

            st.text_area(
                "Original transcript and report",
                value=str(original_content or ""),
                height=350,
                key=f"original_{safe_name}"
            )

            show_report_downloads(
                saved,
                "original",
                safe_name
            )

        with english_tab:

            st.subheader("English Translated Report")

            if english_content:

                st.text_area(
                    "English translation",
                    value=str(english_content),
                    height=350,
                    key=f"english_{safe_name}"
                )

            else:

                st.warning(
                    "English translation is missing. "
                    "Please check the generated report."
                )

            show_report_downloads(
                saved,
                "english",
                safe_name
            )

        return True

    except Exception as error:

        write_log(
            f"Processing failed for {uploaded_file.name}: {error}",
            "error"
        )

        st.error(
            f"Error processing {uploaded_file.name}: {error}"
        )

        return False


# =========================================================
# DASHBOARD
# =========================================================

def show_dashboard(user):

    st.markdown("""
    <div class="vox-header">
        <h1>VOXCRIPT Dashboard</h1>
        <p>
            Transform multilingual audio recordings into
            clear transcripts and structured reports.
        </p>
    </div>
    """, unsafe_allow_html=True)

    history = get_user_history(user)

    total_recordings = len(history)

    languages = len({
        item.get("language", "Unknown")
        for item in history
    })

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Recordings", total_recordings)
    col2.metric("Languages Detected", languages)
    col3.metric(
        "User Role",
        user.get("role", "user").title()
    )

    st.markdown("### Welcome to VOXCRIPT")

    st.write(
        "Upload one or multiple audio recordings. "
        "VOXCRIPT detects the spoken language, creates "
        "an original-language transcript and report, "
        "and generates a separate English report."
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("""
        <div class="vox-card">
            <h3>🎙️ Multilingual Transcription</h3>
            <p>
                Automatically identify the spoken language
                and generate an accurate transcript.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown("""
        <div class="vox-card">
            <h3>📄 Structured Reports</h3>
            <p>
                Generate organised reports in the original
                language and in English.
            </p>
        </div>
        """, unsafe_allow_html=True)


# =========================================================
# UPLOAD PAGE
# =========================================================

def upload_page(user):

    st.title("🎙️ Upload & Process Recordings")

    st.write(
        "Upload audio recordings in supported formats."
    )

    st.info(
        "VOXCRIPT preserves the original-language transcript "
        "and generates a separate English report."
    )

    uploaded_files = st.file_uploader(
        "Choose audio files",
        type=SUPPORTED_EXTENSIONS,
        accept_multiple_files=True,
        help="You can select multiple audio recordings."
    )

    if uploaded_files:

        st.success(
            f"{len(uploaded_files)} recording(s) selected."
        )

        for audio_file in uploaded_files:

            st.write(
                f"📄 {audio_file.name} "
                f"({audio_file.size / 1024:.1f} KB)"
            )

        if st.button(
            "Start Processing",
            type="primary",
            use_container_width=True
        ):

            successful = 0
            failed = 0

            overall_progress = st.progress(0)

            for index, uploaded_file in enumerate(uploaded_files):

                result = process_audio(
                    uploaded_file,
                    user
                )

                if result:
                    successful += 1
                else:
                    failed += 1

                overall_progress.progress(
                    (index + 1) / len(uploaded_files)
                )

                st.divider()

            st.subheader("Processing Summary")

            col1, col2 = st.columns(2)

            col1.metric("Successful", successful)
            col2.metric("Failed", failed)

            if successful:
                st.success(
                    "Your reports are ready. "
                    "Visit Processing History to access them."
                )

            if failed:
                st.warning(
                    "Some recordings could not be processed. "
                    "Check the application logs for details."
                )


# =========================================================
# HISTORY PAGE
# =========================================================

def history_page(user):

    st.title("📚 Processing History")

    history = get_user_history(user)

    st.caption(
        f"Showing {len(history)} of the latest "
        f"{MAX_HISTORY} recordings."
    )

    if not history:

        st.info(
            "No recordings found. Upload an audio file to get started."
        )

        return

    search_text = st.text_input(
        "Search by filename, language or username",
        key="history_search",
        placeholder="Search recordings..."
    )

    filtered_history = [
        item for item in history
        if search_text.lower() in (
            str(item.get("filename", "")) + " " +
            str(item.get("language", "")) + " " +
            str(item.get("username", ""))
        ).lower()
    ]

    if not filtered_history:

        st.warning("No matching recordings found.")
        return

    for index, item in enumerate(filtered_history):

        title = (
            f"{item.get('filename', 'Recording')} | "
            f"{item.get('language', 'Unknown')} | "
            f"{item.get('date', '')}"
        )

        with st.expander(title):

            col1, col2 = st.columns(2)

            col1.write(
                f"**Language:** {item.get('language', 'Unknown')}"
            )

            col2.write(
                f"**Duration:** {item.get('duration', 'N/A')}"
            )

            if user.get("role") == "admin":

                st.write(
                    f"**Uploaded by:** "
                    f"{item.get('username', 'Legacy record')}"
                )

            st.markdown("### Original Transcript")

            st.text_area(
                "Transcript",
                value=item.get("transcript", ""),
                height=220,
                key=f"history_transcript_{index}"
            )

            st.markdown("### Original-language reports")

            for key, label in [
                ("original_markdown_path", "Markdown"),
                ("original_docx_path", "Word"),
            ]:

                value = item.get(key)

                if value and Path(value).is_file():

                    path = Path(value)

                    st.download_button(
                        f"Download Original {label}",
                        data=path.read_bytes(),
                        file_name=path.name,
                        key=f"history_original_{index}_{label}"
                    )

            st.markdown("### English translated reports")

            for key, label in [
                ("english_markdown_path", "Markdown"),
                ("english_docx_path", "Word"),
            ]:

                value = item.get(key)

                if value and Path(value).is_file():

                    path = Path(value)

                    st.download_button(
                        f"Download English {label}",
                        data=path.read_bytes(),
                        file_name=path.name,
                        key=f"history_english_{index}_{label}"
                    )


# =========================================================
# FEEDBACK PAGE
# =========================================================

def feedback_page(user):

    st.title("💬 Feedback")

    st.write(
        "Share your experience with VOXCRIPT."
    )

    with st.form("voxcript_feedback_form"):

        rating = st.slider(
            "Rate your experience",
            min_value=1,
            max_value=5,
            value=5
        )

        category = st.selectbox(
            "Feedback Category",
            [
                "General",
                "Transcription Accuracy",
                "Report Quality",
                "User Interface",
                "Performance",
                "Bug Report",
                "Feature Request",
            ]
        )

        comment = st.text_area(
            "Your Feedback",
            placeholder="Tell us about your experience...",
            height=150
        )

        submitted = st.form_submit_button(
            "Submit Feedback",
            use_container_width=True
        )

    if submitted:

        if not comment.strip():

            st.warning(
                "Please enter your feedback before submitting."
            )

        else:

            try:

                save_feedback(
                    user,
                    rating,
                    category,
                    comment.strip()
                )

                write_log(
                    f"Feedback submitted by {user.get('username')}"
                )

                st.success(
                    "Thank you! Your feedback has been submitted."
                )

            except Exception as error:

                write_log(
                    f"Feedback submission failed: {error}",
                    "error"
                )

                st.error(
                    f"Could not save feedback: {error}"
                )


# =========================================================
# ADMIN: USER MANAGEMENT
# =========================================================

def admin_users_page():

    st.title("👥 User Management")

    st.write(
        "Create user accounts and manage account access."
    )

    with st.expander(
        "Create New User",
        expanded=False
    ):

        with st.form("admin_create_user_form"):

            username = st.text_input(
                "Username",
                placeholder="Enter username"
            )

            password = st.text_input(
                "Temporary Password",
                type="password",
                placeholder="Minimum 8 characters"
            )

            submitted = st.form_submit_button(
                "Create User",
                use_container_width=True
            )

        if submitted:

            if not username.strip():

                st.error("Username is required.")

            elif len(password) < 8:

                st.error(
                    "Password must contain at least 8 characters."
                )

            else:

                success, message = create_user(
                    username.strip(),
                    password,
                    role="user"
                )

                if success:

                    write_log(
                        f"Admin created user: {username}"
                    )

                    st.success(message)
                    st.rerun()

                else:

                    st.error(message)

    st.divider()

    st.subheader("Registered Users")

    users = [
        row_to_dict(row)
        for row in get_all_users()
    ]

    if not users:

        st.info("No users found.")
        return

    for user in users:

        user_id = user.get("id")
        username = user.get("username", "")
        role = user.get("role", "user")
        active = bool(user.get("active", 0))

        with st.container(border=True):

            col1, col2, col3 = st.columns([2, 1, 1])

            with col1:

                st.write(f"**{username}**")

                st.caption(
                    f"Contact: {user.get('contact') or 'Not provided'}"
                )

                st.caption(
                    f"Created: {user.get('created_at', 'Unknown')}"
                )

            with col2:

                st.write(f"Role: {role.title()}")

                if active:
                    st.success("Active")
                else:
                    st.warning("Pending / Inactive")

            with col3:

                if role != "admin":

                    action_label = (
                        "Deactivate" if active else "Activate"
                    )

                    if st.button(
                        action_label,
                        key=f"user_toggle_{user_id}"
                    ):

                        try:

                            set_user_active(
                                user_id,
                                not active
                            )

                            write_log(
                                f"Admin changed account status: {username}"
                            )

                            st.success(
                                "Account status updated."
                            )

                            st.rerun()

                        except Exception as error:

                            write_log(
                                f"Account update failed: {error}",
                                "error"
                            )

                            st.error(
                                f"Could not update account: {error}"
                            )


# =========================================================
# ADMIN: FEEDBACK
# =========================================================

def admin_feedback_page():

    st.title("📩 User Feedback")

    feedback_items = [
        row_to_dict(row)
        for row in get_all_feedback()
    ]

    if not feedback_items:

        st.info(
            "No feedback has been submitted yet."
        )

        return

    st.caption(
        f"{len(feedback_items)} feedback entries"
    )

    for item in feedback_items:

        with st.expander(
            f"{item.get('username', 'User')} | "
            f"{item.get('category', 'General')}"
        ):

            st.write(
                f"**Rating:** {item.get('rating', 'N/A')} / 5"
            )

            st.write(
                f"**Category:** {item.get('category', 'General')}"
            )

            st.write(
                f"**Comment:** {item.get('comment', '')}"
            )

            st.caption(
                f"Submitted: {item.get('created_at', 'Unknown')}"
            )


# =========================================================
# ADMIN: APPLICATION LOGS
# =========================================================

def admin_logs_page():

    st.title("📋 Application Logs")

    if not LOG_FILE.exists():

        st.info(
            "No application logs are available yet."
        )

        return

    try:

        log_content = LOG_FILE.read_text(
            encoding="utf-8",
            errors="replace"
        )

        st.text_area(
            "VOXCRIPT System Logs",
            value=log_content,
            height=450,
            key="admin_log_view"
        )

        st.download_button(
            "Download Log File",
            data=log_content,
            file_name="voxcript.log",
            mime="text/plain"
        )

        if st.button("Refresh Logs"):
            st.rerun()

    except OSError as error:

        st.error(
            f"Unable to read log file: {error}"
        )


# =========================================================
# STARTUP AND AUTHENTICATION
# =========================================================

setup_authentication()

apply_theme()

if not require_login():
    st.stop()


# =========================================================
# CURRENT USER
# =========================================================

current_user = st.session_state.get("user", {})

username = current_user.get("username", "User")
role = current_user.get("role", "user")


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown("""
    <div style="padding:12px 5px 18px 5px;">
        <div style="
            font-size:30px;
            font-weight:900;
            letter-spacing:-1.5px;
            color:#FFFFFF;
        ">
            VOXCRIPT
        </div>

        <div style="
            font-size:11px;
            letter-spacing:1.5px;
            font-weight:800;
            color:#60A5FA;
        ">
            VOICE INTELLIGENCE
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.markdown("#### ACCOUNT")

    st.markdown(
        f"**{username}**  \n"
        f"<span style='color:#CBD5E1;font-size:12px;font-weight:700;'>"
        f"{'Administrator' if role == 'admin' else 'Standard User'}"
        f"</span>",
        unsafe_allow_html=True
    )

    st.divider()

    st.markdown("#### WORKSPACE")

    if role == "admin":

        pages = [
            "Dashboard",
            "Upload & Process",
            "Processing History",
            "User Management",
            "User Feedback",
            "Application Logs",
            "Submit Feedback",
        ]

    else:

        pages = [
            "Dashboard",
            "Upload & Process",
            "Processing History",
            "Submit Feedback",
        ]

    page_icons = {
        "Dashboard": "🏠",
        "Upload & Process": "🎙️",
        "Processing History": "📚",
        "User Management": "👥",
        "User Feedback": "📩",
        "Application Logs": "📋",
        "Submit Feedback": "💬",
    }

    if (
        st.session_state.get("sidebar_navigation")
        not in pages
    ):

        st.session_state["sidebar_navigation"] = "Dashboard"

    selected_page = st.radio(
        "Navigation",
        pages,
        format_func=lambda page: (
            f"{page_icons.get(page, '•')}   {page}"
        ),
        key="sidebar_navigation",
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("""
    <div style="
        color:#CBD5E1;
        font-size:11px;
        font-weight:700;
        text-align:center;
        padding:8px 0;
    ">
        VOXCRIPT • VOICE INTELLIGENCE
    </div>
    """, unsafe_allow_html=True)

    if st.button(
        "↪ Logout",
        use_container_width=True
    ):

        write_log(
            f"User logged out: {username}"
        )

        logout()


# =========================================================
# PAGE ROUTING
# =========================================================

if selected_page == "Dashboard":

    show_dashboard(current_user)

elif selected_page == "Upload & Process":

    upload_page(current_user)

elif selected_page == "Processing History":

    history_page(current_user)

elif selected_page == "User Management":

    if role == "admin":
        admin_users_page()
    else:
        st.error("Access denied.")

elif selected_page == "User Feedback":

    if role == "admin":
        admin_feedback_page()
    else:
        st.error("Access denied.")

elif selected_page == "Application Logs":

    if role == "admin":
        admin_logs_page()
    else:
        st.error("Access denied.")

elif selected_page == "Submit Feedback":

    feedback_page(current_user)
