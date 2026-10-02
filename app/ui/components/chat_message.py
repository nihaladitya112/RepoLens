import streamlit as st
from app.models.chat_models import ChatMessage
from app.ui.components.chat_citation import render_citation

def render_chat_message(message: ChatMessage):
    with st.chat_message(message.role):
        st.markdown(message.content)
        
        if message.citations:
            with st.expander(f"📚 Sources & Citations ({len(message.citations)})"):
                for i, citation in enumerate(message.citations):
                    st.markdown(f"**[{i+1}]**")
                    render_citation(citation)
                    if i < len(message.citations) - 1:
                        st.divider()
