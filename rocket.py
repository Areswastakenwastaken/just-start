"""The rocket trip: today's points are fuel that flies you away from Earth.

This file holds the facts of the trip. trip.html draws and animates it.
"""
import json
from pathlib import Path

import streamlit as st

import store

PAGE = Path(__file__).with_name("trip.html")
LIGHT_YEAR = 9.46e12  # in km

# (name, fuel needed, rough distance from Earth in km)
# A typical task earns about 70: seven steps (35) and finishing it (35).
# trip.html has one drawing for each place, in this order.
PLACES = [
    ("Earth", 0, 0),
    ("Mount Everest", 10, 8.849),
    ("the ionosphere", 20, 80),
    ("the Space Station", 30, 400),
    ("the Moon", 40, 384_400),
    ("Mars", 140, 225e6),
    ("Jupiter", 220, 780e6),
    ("Saturn", 320, 1.4e9),
    ("Neptune", 450, 4.5e9),
    ("Proxima Centauri", 650, 4.2 * LIGHT_YEAR),
    ("the centre of the Milky Way", 900, 26_000 * LIGHT_YEAR),
    ("the Andromeda galaxy", 1200, 2.5e6 * LIGHT_YEAR),
    ("the edge of the observable universe", 1600, 46e9 * LIGHT_YEAR),
]

# (distance from Earth in km, what the rocket passes there, small drawing or None)
FACTS = [
    (100, "space begins here", None),
    (35_786, "TV satellites orbit here", "satellite"),
    (1.5e6, "Webb space telescope", "telescope"),
    (40e6, "Venus, at its closest", None),
    (400e6, "the asteroid belt", "asteroids"),
    (1.08e9, "light takes an hour to get here", None),
    (2.9e9, "Uranus drifts by", None),
    (26e9, "Voyager 1, our furthest probe", "probe"),
    (3e12, "icy comets sleep here", None),
    (120 * LIGHT_YEAR, "our first radio signals", None),
    (1_340 * LIGHT_YEAR, "Orion nebula", None),
    (160_000 * LIGHT_YEAR, "leaving our galaxy", None),
    (54e6 * LIGHT_YEAR, "the Virgo cluster", None),
    (2.4e9 * LIGHT_YEAR, "a quasar burns here", None),
]


def last_place(fuel):
    """The position in PLACES of the furthest place reached."""
    return max(i for i, place in enumerate(PLACES) if place[1] <= fuel)


def draw(fuel, show_title):
    """Fill the window with the trip. The rocket flies on when the fuel goes up."""
    # trip.html reads this hidden note, so the scene never has to reload
    st.html(f'<i class="trip" data-fuel="{fuel}" data-title="{int(show_title)}"></i>')
    trip = {
        "places": [{"name": name, "fuel": need, "km": km} for name, need, km in PLACES],
        "facts": [{"km": km, "text": text, "art": art} for km, text, art in FACTS],
        "big": store.FINISH_POINTS,  # this much fuel at once gets confetti
    }
    page = PAGE.read_text(encoding="utf-8")
    st.iframe(page.replace("/*TRIP_DATA*/null", json.dumps(trip)), height=400)
