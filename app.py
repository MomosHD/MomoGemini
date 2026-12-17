import requests
import streamlit as st
import streamlit.components.v1 as components
from google import genai

import requests
import streamlit as st

USUARIO = "MomosHD"
REPO = "Momos-Painted"
RAMA = "main"      # Si tu rama principal en Momos-Painted se llama master, cámbialo a "master"
CARPETA = "master" # Si tus PNG están en la raíz y no dentro de una carpeta master/, pon ""

RUTA = f"{RAMA}/{CARPETA}".strip("/")
BASE_URL = f"https://githubusercontent.com{USUARIO}/{REPO}/{RUTA}"
API_URL = f"https://github.com{USUARIO}/{REPO}/contents/{CARPETA}?ref={RAMA}"

@st.cache_data(ttl=3600)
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

def _activar_momos_globales():
    _orig_markdown = st.markdown
    st.markdown = lambda body, *a, **kw: _orig_markdown(
        _reemplazar_momos(body), *a, **({**kw, "unsafe_allow_html": True} if isinstance(body, str) else kw)
    )

    _orig_write = st.write
    def _nuevo_write(*args, **kwargs):
        nuevos = [_reemplazar_momos(a) if isinstance(a, str) else a for a in args]
        if any(isinstance(a, str) and "<img src=" in a for a in nuevos):
            for n in nuevos:
                _orig_markdown(n, unsafe_allow_html=True) if isinstance(n, str) else _orig_write(n, **kwargs)
        else:
            _orig_write(*args, **kwargs)
    st.write = _nuevo_write

    # Soporta respuestas en streaming de chat (st.write_stream)
    if hasattr(st, "write_stream"):
        _orig_stream = st.write_stream
        def _nuevo_stream(stream, *args, **kwargs):
            def _generador():
                for chunk in stream:
                    yield _reemplazar_momos(chunk) if isinstance(chunk, str) else chunk
            return _orig_stream(_generador(), *args, **kwargs)
        st.write_stream = _nuevo_stream

_activar_momos_globales()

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
