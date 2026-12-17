import requests
import streamlit as st
import streamlit.components.v1 as components
from google import genai

import requests

USUARIO = "MomosHD"
REPO = "Momos-Painted"
BASE_URL = f"https://githubusercontent.com{USUARIO}/{REPO}/main/master"


@st.cache_data(ttl=3600)
def obtener_momos_disponibles():
  api = f"https://github.com{USUARIO}/{REPO}/contents/master?ref=main"
  try:
    res = requests.get(api, timeout=5)
    if res.status_code == 200:
      return {
          f["name"].replace(".png", "")
          for f in res.json()
          if f["name"].endswith(".png")
      }
  except Exception:
    pass
  return set()

DISPONIBLES = obtener_momos_disponibles()


def _reemplazar_momos(texto, tamano=24):
  if not isinstance(texto, str):
    return texto
  return "".join(
      f'<img src="{BASE_URL}/{ord(c):x}.png" width="{tamano}"'
      ' style="vertical-align:middle; display:inline;">'
      if f"{ord(c):x}" in DISPONIBLES
      else c
      for c in texto
  )


def _activar_momos_globales():
  # Sobrescribe st.markdown
  _orig_markdown = st.markdown
  st.markdown = lambda body, *a, **kw: _orig_markdown(
      _reemplazar_momos(body),
      *a,
      **{**kw, "unsafe_allow_html": True} if isinstance(body, str) else kw,
  )

  # Sobrescribe st.write
  _orig_write = st.write

  def _nuevo_write(*args, **kwargs):
    nuevos = [
        _reemplazar_momos(a)
        if isinstance(a, str) and any(f"{ord(c):x}" in DISPONIBLES for c in a)
        else a
        for a in args
    ]
    if any(isinstance(a, str) and "<img src=" in a for a in nuevos):
      for n in nuevos:
        if isinstance(n, str):
          _orig_markdown(n, unsafe_allow_html=True)
        else:
          _orig_write(n, **kwargs)
    else:
      _orig_write(*args, **kwargs)

  st.write = _nuevo_write

  # Sobrescribe títulos y avisos
  for fn_name, size in [
      ("title", 36),
      ("header", 28),
      ("subheader", 24),
      ("caption", 16),
      ("success", 22),
      ("info", 22),
      ("warning", 22),
      ("error", 22),
  ]:
    orig = getattr(st, fn_name)
    setattr(
        st,
        fn_name,
        lambda body, *a, _o=orig, _s=size, **kw: _o(
            _reemplazar_momos(body, _s), *a, **kw
        ),
    )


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
