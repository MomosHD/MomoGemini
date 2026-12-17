import requests
import streamlit as st
import streamlit.components.v1 as components
from google import genai

USUARIO = "momoshd"
REPO = "Momos-Painted"
RAMA = "main"      # Cambia a "master" si tu rama principal se llama master
CARPETA = "master" # Cambia a "" si los PNG están en la raíz y no dentro de master/

RUTA = f"{RAMA}/{CARPETA}".strip("/")
BASE_URL = f"https://githubusercontent.com{USUARIO}/{REPO}/{RUTA}"
API_URL = f"https://github.com{USUARIO}/{REPO}/contents/{CARPETA}?ref={RAMA}"

@st.cache_data(ttl=300)
def obtener_momos_disponibles():
    try:
        res = requests.get(API_URL, timeout=5)
        if res.status_code == 200:
            return {f["name"].replace(".png", "").lower() for f in res.json() if f["name"].endswith(".png")}
    except Exception:
        pass
    return set()

DISPONIBLES = obtener_momos_disponibles()

def _reemplazar_momos(texto, tamano=24):
    if not isinstance(texto, str) or not DISPONIBLES:
        return texto
    return "".join(
        f'<img src="{BASE_URL}/{ord(c):x}.png" width="{tamano}" style="vertical-align:middle; display:inline; margin:0 2px;">'
        if f"{ord(c):x}" in DISPONIBLES else c
        for c in texto
    )

# Intercepta el motor interno de DeltaGenerator (cubre st.markdown, st.write y st.chat_message)
from streamlit.delta_generator import DeltaGenerator

_orig_dg_markdown = DeltaGenerator.markdown
def _nuevo_dg_markdown(self, body, *a, **kw):
    if isinstance(body, str) and DISPONIBLES:
        nuevo = _reemplazar_momos(body)
        if nuevo != body:
            kw["unsafe_allow_html"] = True
            return _orig_dg_markdown(self, nuevo, *a, **kw)
    return _orig_dg_markdown(self, body, *a, **kw)

DeltaGenerator.markdown = _nuevo_dg_markdown

st.title("MomoGemini")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

for msg in st.session_state.mensajes:
    with st.chat_message(msg["rol"]):
        st.markdown(msg["contenido"])

if prompt := st.chat_input("Escribe tu mensaje aquí..."):
    st.session_state.mensajes.append({"rol": "user", "contenido": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        historial = "\n".join([f"{m['rol']}: {m['contenido']}" for m in st.session_state.mensajes])
        respuesta = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=historial
        )
        st.markdown(respuesta.text)

    st.session_state.mensajes.append({"rol": "assistant", "contenido": respuesta.text})
