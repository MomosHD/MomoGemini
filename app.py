import streamlit as st
import streamlit.components.v1 as components
from google import genai

st.title("MomoGemini")

components.html(
    """
    <script>
    const doc = window.parent.document;
    const host = "https://cdn." + "jsdelivr.net";
    const scriptUrl = host + "/npm/@twemoji/api@latest/dist/twemoji.min.js";
    const assetsBase = host + "/gh/jdecked/twemoji@latest/assets/";

    if (!doc.getElementById("twemoji-css")) {
      const style = doc.createElement("style");
      style.id = "twemoji-css";
      style.textContent = `
        img.emoji {
          height: 1em;
          width: 1em;
          margin: 0 .05em 0 .1em;
          vertical-align: -0.1em;
        }
      `;
      doc.head.appendChild(style);
    }

    let scheduled = false;
    const parseAll = () => {
      const tw = window.parent.twemoji;
      if (!tw || scheduled) return;
      scheduled = true;
      requestAnimationFrame(() => {
        scheduled = false;
        tw.parse(doc.body, {
          base: assetsBase,
          folder: "svg",
          ext: ".svg",
        });
      });
    };

    const existing = doc.getElementById("twemoji-script");
    if (existing && existing.src !== scriptUrl) {
      existing.remove();
    }

    if (!doc.getElementById("twemoji-script")) {
      const s = doc.createElement("script");
      s.id = "twemoji-script";
      s.src = scriptUrl;
      s.crossOrigin = "anonymous";
      s.onload = () => {
        parseAll();
        setTimeout(parseAll, 400);
        if (!window.parent.__twemojiObserver) {
          const obs = new MutationObserver(() => parseAll());
          obs.observe(doc.body, { childList: true, subtree: true });
          window.parent.__twemojiObserver = obs;
        }
      };
      doc.head.appendChild(s);
    } else {
      parseAll();
      setTimeout(parseAll, 400);
    }
    </script>
    """,
    height=0,
)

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
