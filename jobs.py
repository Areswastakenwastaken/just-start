"""Drafts a job application from a resume. Run with: streamlit run jobs.py"""
import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # must come before the imports below, which read settings

import coach
import reader
from voice import MOCK, get_client


def draft(resume, job):
    if MOCK:
        return "Practice draft: Dear hiring team, I would like to apply for this role."
    reply = get_client().chat.completions_v2(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content":
                "Write a job application email under 180 words, with a subject line. "
                "Use only facts from the resume and never invent skills or experience. "
                "After it, list what the job asks for that the resume does not show."},
            {"role": "user", "content":
                coach.attach("My resume", resume) + coach.attach("Job post", job)},
        ],
        reasoning_effort="low",
        max_tokens=8192,  # hidden thinking counts too
    )
    return reply.choices[0].message.content or "No reply came back. Please try again."


st.title("Apply to a job")
file = st.file_uploader("Your resume", type=reader.FILE_TYPES, max_upload_size=reader.MAX_MB)
job = st.text_area("Paste the job post")

if st.button("Draft my application") and file and job.strip():
    try:
        with st.spinner("Writing..."):
            resume = reader.read_file(file.name, file.getvalue())
            st.session_state.draft = draft(resume, job)
    except Exception as error:
        st.error(f"Something went wrong: {error}")

if "draft" in st.session_state:
    st.text_area("Check and edit, then send it yourself", key="draft", height=350)
