"""The coach's star: it grows old as you get things done, and ends as a black hole.

This file holds the stages of its life. trip.html draws the star and the sky.
"""
import json
from pathlib import Path

import streamlit as st

import store

PAGE = Path(__file__).with_name("trip.html")

# (what the star is now, points needed today)
# A typical task earns about 70: seven steps (35) and finishing it (35). So one task turns
# the star yellow, and four make a black hole. Every morning starts with a new star.
STAGES = [
    ("a young blue star", 0),
    ("a white star", 35),
    ("a yellow star", 70),
    ("an orange star", 120),
    ("a red giant", 170),
    ("a dying star", 225),
    ("a black hole", 280),
]


def stage(points):
    """What the star is after this many points."""
    return [name for name, need in STAGES if need <= points][-1]


def draw(points, show_title):
    """Fill the window with the sky and the star. The star ages when the points go up."""
    # trip.html reads this hidden note, so the scene never has to reload
    st.html(f'<i class="trip" data-points="{points}" data-title="{int(show_title)}"></i>')
    life = {
        "stages": [{"name": name, "points": need} for name, need in STAGES],
        "big": store.FINISH_POINTS,  # this many points at once gets more sparks
    }
    page = PAGE.read_text(encoding="utf-8")
    st.iframe(page.replace("/*LIFE_DATA*/null", json.dumps(life)), height=400)
