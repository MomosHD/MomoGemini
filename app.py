import requests
import emoji
import re
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from streamlit.delta_generator import DeltaGenerator

USUARIO = "MomosHD"
REPO = "Momos-Painted"
RAMA = "main"      # Cambia a "master" si tu rama principal se llama master
CARPETA = "master" # Cambia a "" si los PNG están en la raíz (sin carpeta master)

HOST_RAW = "raw." + "githubusercontent.com"
HOST_API = "api." + "github.com"

RUTA = f"{RAMA}/{CARPETA}".strip("/")
BASE_URL = f"https://{HOST_RAW}/{USUARIO}/{REPO}/{RUTA}"
API_URL = f"https://{HOST_API}/repos/{USUARIO}/{REPO}/contents/{CARPETA}?ref={RAMA}"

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

def _reemplazar_momos(texto, tamano=20):
    if not isinstance(texto, str) or not DISPONIBLES:
        return texto

    def _convertir_bloque(trozo):
        resultado = []
        for token in emoji.analyze(trozo, non_emoji=True):
            if isinstance(token.value, emoji.EmojiMatch):
                # Une los codepoints con guiones e ignora fe0f/fe0e para coincidir con tus PNG
                codigos = [
                    f"{ord(c):x}" for c in token.chars
                    if f"{ord(c):x}" not in ("fe0f", "fe0e")
                ]
                nombre_archivo = "-".join(codigos)
                if nombre_archivo in DISPONIBLES:
                    resultado.append(
                        f'<img src="{BASE_URL}/{nombre_archivo}.png" width="{tamano}" style="vertical-align:middle; display:inline; margin:0 2px;">'
                    )
                else:
                    resultado.append(token.chars)
            else:
                resultado.append(token.chars)
        return "".join(resultado)

    # Respeta los bloques entre comillas invertidas `...` para que no salga HTML escrito
    partes = re.split(r"(`[^`]+`)", texto)
    return "".join(p if p.startswith("`") and p.endswith("`") else _convertir_bloque(p) for p in partes)

_orig_markdown = DeltaGenerator.markdown
def _nuevo_markdown(self, body, *a, **kw):
    if isinstance(body, str) and DISPONIBLES:
        nuevo = _reemplazar_momos(body)
        if nuevo != body:
            kw["unsafe_allow_html"] = True
            return _orig_markdown(self, nuevo, *a, **kw)
    return _orig_markdown(self, body, *a, **kw)

_orig_write = DeltaGenerator.write
def _nuevo_write(self, *args, **kwargs):
    if DISPONIBLES and any(isinstance(a, str) and _reemplazar_momos(a) != a for a in args):
        for a in args:
            if isinstance(a, str):
                _orig_markdown(self, _reemplazar_momos(a), unsafe_allow_html=True)
            else:
                _orig_write(self, a, **kwargs)
        return
    return _orig_write(self, *args, **kwargs)

DeltaGenerator.markdown = _nuevo_markdown
DeltaGenerator.write = _nuevo_write

st.title("MomoGemini")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

for msg in st.session_state.mensajes:
    with st.chat_message(msg["rol"]):
        st.markdown(_reemplazar_momos(msg["contenido"]), unsafe_allow_html=True)

if prompt := st.chat_input("Escribe tu mensaje aquí..."):
    st.session_state.mensajes.append({"rol": "user", "contenido": prompt})
    with st.chat_message("user"):
        st.markdown(_reemplazar_momos(prompt), unsafe_allow_html=True)

    with st.chat_message("assistant"):
        historial = "\n".join([f"{m['rol']}: {m['contenido']}" for m in st.session_state.mensajes])
        respuesta = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=historial
        )
        st.markdown(_reemplazar_momos(respuesta.text), unsafe_allow_html=True)

    st.session_state.mensajes.append({"rol": "assistant", "contenido": respuesta.text})
