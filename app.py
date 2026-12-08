import streamlit as st
from google import genai

st.title("MomoGemini")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if not api_key:
    st.info("Abre el menú lateral (flecha arriba a la izquierda) y pega tu API Key.")
    st.stop()

client = genai.Client(api_key=api_key)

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
        respuesta = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        st.markdown(respuesta.text)

    st.session_state.mensajes.append({"rol": "assistant", "contenido": respuesta.text})
