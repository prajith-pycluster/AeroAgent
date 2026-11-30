"""
Footer and System Diagnostics component for Tevelo.
"""
import os
import streamlit as st


def render_tevelo_footer(u_id: str):
    st.divider()
    st.markdown(
        """
        <div style="padding: 0.5rem 0; color: var(--text-secondary); font-size: 0.875rem;">
            <div>
                <strong style="color: var(--text-primary); font-family: var(--font-heading);">✈️ Tevelo</strong> — Intelligent Travel, Effortlessly Planned
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown("### 🛠️ Developer &amp; System Diagnostics")
        d_col1, d_col2 = st.columns([1.5, 2])
        with d_col1:
            st.markdown(f"**Traveler Profile ID:** `{u_id}`")
            thread_id = st.session_state.get("thread_id", "default_thread")
            st.caption(f"Session Thread: `{thread_id}`")
        with d_col2:
            model_opts = [
                "openai/gpt-oss-120b (Groq Flagship)",
                "openai/gpt-oss-20b (Groq Fast)",
                "qwen/qwen3.8-27b (Groq Qwen)",
                "gemini-3.8-flash (Google Gemini)",
            ]
            curr_idx = 0
            for idx, m in enumerate(model_opts):
                if os.environ.get("GROQ_MODEL", "") in m:
                    curr_idx = idx
                    break
            selected_model_option = st.selectbox(
                "AI Reasoning Engine",
                model_opts,
                index=curr_idx,
                key="dev_model_select",
            )
            chosen_model_id = selected_model_option.split(" ")[0]
            os.environ["GROQ_MODEL"] = chosen_model_id
            if "gemini" in chosen_model_id:
                os.environ["GEMINI_MODEL"] = chosen_model_id
