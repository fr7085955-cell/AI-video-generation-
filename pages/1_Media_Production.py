"""AI Creator Studio — media production tools."""
import streamlit as st

from src.media_ui import render_media_studio

st.set_page_config(page_title="Media Production · AI Creator Studio", page_icon="🎬", layout="wide")
render_media_studio()
