
import streamlit as st
import pandas as pd
import argostranslate.translate as argos
import argostranslate.package as argos_package

from gtts import gTTS
from io import BytesIO
from collections import deque


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="LanguageTranslator",
    page_icon="🌍",
    layout="wide"
)


# ==========================================
# SUPPORTED LANGUAGES
# ==========================================

LANGUAGES = {
    "English": "en",
    "Hindi": "hi",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Japanese": "ja"
}


# ==========================================
# INSTALL ARGOS LANGUAGE MODELS
# ==========================================

@st.cache_resource
def setup_argos_models():

    required_pairs = [
        ("en", "hi"), ("hi", "en"),
        ("en", "es"), ("es", "en"),
        ("en", "fr"), ("fr", "en"),
        ("en", "de"), ("de", "en"),
        ("en", "ja"), ("ja", "en")
    ]

    missing = []

    # Update the available model list
    argos_package.update_package_index()

    available = argos_package.get_available_packages()

    installed = argos_package.get_installed_packages()

    installed_pairs = {
        (p.from_code, p.to_code)
        for p in installed
    }

    for source, target in required_pairs:

        if (source, target) in installed_pairs:
            continue

        package = next(
            (
                p for p in available
                if p.from_code == source
                and p.to_code == target
            ),
            None
        )

        if package is None:
            missing.append(f"{source} to {target}")
            continue

        try:
            downloaded_package = package.download()

            argos_package.install_from_path(
                downloaded_package
            )

            installed_pairs.add((source, target))

        except Exception as error:

            missing.append(
                f"{source} to {target}: {error}"
            )

    return missing


# Prepare language models
with st.spinner("Preparing translation models..."):

    try:
        missing_models = setup_argos_models()

    except Exception as error:
        missing_models = [str(error)]


if missing_models:

    st.warning(
        "Some language models could not be installed. "
        "Some translation directions may not work."
    )


# ==========================================
# SESSION STATE
# ==========================================

if "history" not in st.session_state:
    st.session_state.history = []

if "result" not in st.session_state:
    st.session_state.result = ""

if "audio_data" not in st.session_state:
    st.session_state.audio_data = None

if "source_lang" not in st.session_state:
    st.session_state.source_lang = "English"

if "target_lang" not in st.session_state:
    st.session_state.target_lang = "Hindi"


# ==========================================
# FIND TRANSLATION ROUTE
# ==========================================

def find_translation_path(source, target):

    installed_languages = argos.get_installed_languages()

    language_map = {
        language.code: language
        for language in installed_languages
    }

    if source not in language_map or target not in language_map:
        return None

    queue = deque([(source, [])])

    visited = {source}

    while queue:

        current, path = queue.popleft()

        if current == target:
            return path

        for translation in language_map[current].translations_from:

            next_code = translation.to_lang.code

            if next_code not in visited:

                visited.add(next_code)

                queue.append(
                    (next_code, path + [translation])
                )

    return None


# ==========================================
# TRANSLATION FUNCTION
# ==========================================

def translate_text(text, source, target):

    if source == target:
        return text

    path = find_translation_path(source, target)

    if not path:

        raise ValueError(
            "Translation model not available for this "
            "language direction. Please check the installed models."
        )

    translated_text = text

    for translation in path:

        translated_text = translation.translate(
            translated_text
        )

    return translated_text


# ==========================================
# SWAP LANGUAGES
# ==========================================

def swap_languages():

    source = st.session_state.source_lang

    st.session_state.source_lang = (
        st.session_state.target_lang
    )

    st.session_state.target_lang = source


# ==========================================
# HEADER
# ==========================================

st.markdown(
    """
    <div style="text-align:center; padding:15px;">

        <h1 style="color:#7656D6;">
            🌍 LanguageTranslator
        </h1>

        <h3>Smart Multilingual Translation Assistant</h3>

        <p>Break language barriers. Connect with the world.</p>

    </div>
    """,
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# LANGUAGE SELECTION
# ==========================================

col1, col2, col3 = st.columns([5, 1, 5])

with col1:

    st.selectbox(
        "Translate From",
        list(LANGUAGES.keys()),
        key="source_lang"
    )

with col2:

    st.write("")
    st.write("")

    st.button(
        "⇄",
        on_click=swap_languages,
        help="Swap languages"
    )

with col3:

    st.selectbox(
        "Translate To",
        list(LANGUAGES.keys()),
        key="target_lang"
    )


source_code = LANGUAGES[
    st.session_state.source_lang
]

target_code = LANGUAGES[
    st.session_state.target_lang
]

st.divider()


# ==========================================
# TEXT INPUT
# ==========================================

st.subheader("Enter Your Text")

input_text = st.text_area(
    "Text to translate",
    height=160,
    max_chars=5000,
    placeholder="Type or paste your text here...",
    key="input_text"
)

st.caption(
    f"Characters: {len(input_text)} / 5000"
)


# ==========================================
# TRANSLATE BUTTON
# ==========================================

if st.button(
    "🌐 Translate Text",
    type="primary",
    use_container_width=True
):

    if not input_text.strip():

        st.warning("Please enter some text first.")

    else:

        try:

            with st.spinner("Translating your text..."):

                translated = translate_text(
                    input_text,
                    source_code,
                    target_code
                )

                st.session_state.result = translated

                st.session_state.audio_data = None

                st.session_state.history.append({

                    "Source Language":
                        st.session_state.source_lang,

                    "Target Language":
                        st.session_state.target_lang,

                    "Original Text":
                        input_text,

                    "Translated Text":
                        translated

                })

            st.success("Translation completed!")

        except Exception as error:

            st.error(
                f"Translation Error: {error}"
            )


# ==========================================
# TRANSLATION OUTPUT
# ==========================================

if st.session_state.result:

    st.divider()

    st.subheader("Translated Text")

    st.text_area(
        "Your translated result",
        value=st.session_state.result,
        height=160,
        disabled=True
    )

    st.code(
        st.session_state.result,
        language=None
    )


    # ======================================
    # TEXT TO SPEECH
    # ======================================

    st.subheader("🔊 Listen to Translation")

    if st.button("Generate Speech"):

        try:

            audio = BytesIO()

            speech = gTTS(
                text=st.session_state.result,
                lang=target_code
            )

            speech.write_to_fp(audio)

            audio.seek(0)

            st.session_state.audio_data = (
                audio.getvalue()
            )

        except Exception as error:

            st.error(
                f"Speech generation failed: {error}"
            )

    if st.session_state.audio_data:

        st.audio(
            st.session_state.audio_data,
            format="audio/mp3"
        )


# ==========================================
# TRANSLATION HISTORY
# ==========================================

st.divider()

st.subheader("📚 Translation History")

if st.session_state.history:

    history_df = pd.DataFrame(
        st.session_state.history
    )

    st.dataframe(
        history_df,
        use_container_width=True
    )

    csv_data = history_df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "⬇ Download History as CSV",
        data=csv_data,
        file_name="translation_history.csv",
        mime="text/csv"
    )

    if st.button("Clear History"):

        st.session_state.history = []

        st.rerun()

else:

    st.info(
        "Your translation history will appear here."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:gray;">

        <p>Made with Python and Streamlit</p>

        <p>
            LanguageTranslator |
            CodeAlpha AI Internship Project
        </p>

    </div>
    """,
    unsafe_allow_html=True
)
