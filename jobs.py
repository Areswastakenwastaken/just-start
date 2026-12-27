"""Drafts a job application from a resume. Run with: streamlit run jobs.py"""
import os

import streamlit as st
from pathlib import Path

from dotenv import load_dotenv

import safe

safe.load_keys(Path(os.getenv("UNSTUCK_FOLDER") or Path.home() / "Unstuck"))  # the locked key
load_dotenv()  # must come before the imports below, which read settings

import coach
import reader
from voice import MOCK, get_client


def draft(resume, job, wanted):
    if MOCK:
        return "Practice draft: Dear hiring team, I would like to apply for this role."
    reply = get_client().chat.completions_v2(
        model="sarvam-105b",
        messages=[
            {"role": "system", "content":
                "Write a job application email under 180 words, with a subject line. "
                "Use only facts from the resume and never invent skills or experience. "
                "After it, list what the job asks for that the resume does not show, "
                "and say if the job does not match the kind the user wants."},
            {"role": "user", "content":
                f"Kind of job I want: {wanted}\n"
                + coach.attach("My resume", resume) + coach.attach("Job post", job)},
        ],
        reasoning_effort="low",
        max_tokens=8192,  # hidden thinking counts too
    )
    return reply.choices[0].message.content or "No reply came back. Please try again."


st.title("Apply to a job")
wanted = st.text_input("What kind of jobs do you want to apply for?",
                       placeholder="e.g. data science internship, remote or Bengaluru")
file = st.file_uploader("Your resume", type=reader.FILE_TYPES, max_upload_size=reader.MAX_MB)
job = st.text_area("Paste the job post")

if st.button("Draft my application") and wanted.strip() and file and job.strip():
    try:
        with st.spinner("Writing..."):
            resume = reader.read_file(file.name, file.getvalue())
            st.session_state.draft = draft(resume, job, wanted)
    except Exception as error:
        st.error(f"Something went wrong: {error}")

if "draft" in st.session_state:
    st.text_area("Check and edit, then send it yourself", key="draft", height=350)