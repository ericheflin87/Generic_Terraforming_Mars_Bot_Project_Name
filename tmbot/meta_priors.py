"""Soft competitive-meta priors for corps, preludes, and cornerstone cards.

Values are M€-equivalent biases layered on top of behavior rollouts. They are
situational hints from public win-rate / tier data (see META.md), not hard scripts.
"""

# Corporation prior: approximate M€ bias from win-rate / tier consensus.
# Positive = stronger than behavior.json alone suggests; negative = weaker.
CORP_PRIOR = {
    # S / strong
    "CrediCor": 8, "Vitor": 9, "Point Luna": 8, "Manutech": 10, "Poseidon": 7,
    "Teractor": 5, "Saturn Systems": 4, "Cheung Shing MARS": 4, "Valley Trust": 3,
    "Philares": 6, "Splice": 5, "Aridor": 4, "Factorum": 3, "Lakefront Resorts": 3,
    "Morning Star Inc.": 4, "Celestic": 2, "Stormcraft Incorporated": 2,
    "Tharsis Republic": 2,  # stronger in 4–5p (adjusted in code)
    "Ecoline": 3,  # stronger in 2p
    "Interplanetary Cinematics": 1, "Mining Guild": 0, "PhoboLog": -1,
    "Inventrix": -2, "Robinson Industries": -3, "Recyclon": -2, "Arklight": -2,
    "United Nations Mars Initiative": -5, "Helion": -4, "Thorgate": -4,
    "Polyphemos": -5, "Aphrodite": -2, "Viron": -1, "Pharmacy Union": 4,
    "Mons Insurance": 2, "Utopia Invest": 3, "Terralabs Research": 1,
    "Septem Tribus": 3, "Arcadian Communities": 0, "Pristar": -1,
    "Astrodrill": 0, "Nirgal Enterprises": -2, "Curiosity II": 1,
}

# Prelude prior
PRELUDE_PRIOR = {
    "Business Empire": 10, "Allied Bank": 8, "Metals Company": 9,
    "Great Aquifer": 8, "Aquifer Turbines": 7, "UNMI Contractor": 9,
    "Power Generation": 7, "Corporate Archives": 8, "Galilean Mining": 6,
    "Huge Asteroid": 5, "Dome Farming": 5, "Biolab": 4, "Experimental Forest": 5,
    "Ecology Experts": 4, "Excentric Sponsor": 5, "Acquired Space Agency": 3,
    "Supply Drop": 4, "Self-Sufficient Settlement": 3, "Smelting Plant": 4,
    "Io Research Outpost": 5, "Loan": 2, "Mohole": 3, "Mohole Excavation": 4,
    "Nitrogen Shipment": 3, "Orbital Construction Yard": 4, "Polar Industries": 5,
    "Psychrophiles": 3, "Research Network": 4, "Society Support": 2,
    "Biofuels": -4, "Donation": -3, "Biosphere Support": -3, "Early Settlement": -2,
    "Head Start": -1, "Mining Operations": 3, "Martian Industries": 3,
    "New Partner": 5, "Double Down": 6, "Merger": 2,
}

# Cornerstone cards: draft denial / priority keep. Values are hate-draft weight.
ENGINE_CORNERSTONES = {
    "AI Central": 12, "Mars University": 10, "Earth Catapult": 11,
    "Research Outpost": 9, "Anti-Gravity Technology": 10, "Olympus Conference": 8,
    "Inventors' Guild": 7, "Inventor's Guild": 7, "Business Network": 5,
    "Restricted Area": 6, "Development Center": 6, "Space Station": 5,
    "Earth Office": 6, "Mass Converter": 5, "Quantum Extractor": 6,
    "Advanced Alloys": 5, "Optimal Aerobraking": 4,
}
RUSH_CORNERSTONES = {
    "Deimos Down": 9, "Giant Ice Asteroid": 9, "Nitrogen-Rich Asteroid": 7,
    "Soletta": 7, "Asteroid": 4, "Comet": 5, "Big Asteroid": 6,
    "Lava Flows": 5, "Aquifer Pumping": 4, "GHG Factories": 5,
    "Power Infrastructure": 3, "Imported GHG": 4, "Tocopia Founding": 4,
}
VP_ENGINE_CARDS = {
    "Pets": 8, "Ecological Zone": 9, "Ants": 7, "Predators": 8,
    "Security Fleet": 6, "Physics Complex": 7, "Refugee Camps": 6,
    "Birds": 6, "Fish": 6, "Small Animals": 5, "Livestock": 6,
    "Herbivores": 5, "Decomposers": 5, "Viral Enhancers": 6,
    "Miranda Resort": 5, "Water Import From Europa": 4,
    "Ganymede Colony": 5, "Io Mining Industries": 6, "Jupiter Floating Station": 5,
    "Space Elevator": 5, "Protected Habitats": 4,
    # Moon / fan VP engines (game 5: Luna Senate 11, Copernicus Tower 11, Arkship 10)
    "Luna Senate": 10, "Copernicus Tower": 10, "Pride of the Earth Arkship": 9,
    "Off-World City Living": 8, "Luna Archives": 7, "Moon Tether": 6,
    "The Archean Foundation": 5, "Nanotech Industries": 5,
}

# Cards that fix income (negative MC prod recovery)
INCOME_FIX = {
    "Investment Loan", "Indentured Workers", "Martian Rails", "Toll Station",
    "Commercial District", "Corporate Stronghold", "Space Hotels", "Earth Catapult",
    "Anti-Gravity Technology", "Research Outpost", "Medical Lab", "Power Plant",
    "Acquired Company", "Media Archives", "Sponsors", "Miranda Resort",
}


def corp_bias(name, np=3, moon_required=False):
    v = float(CORP_PRIOR.get(name, 0)) + fan_corp_bias(name, np, moon_required)
    if name == "Tharsis Republic" and np >= 4:
        v += 4
    if name == "Ecoline" and np <= 2:
        v += 3
    if name == "Helion" and np >= 4:
        v -= 2
    return v


def prelude_bias(name):
    return float(PRELUDE_PRIOR.get(name, 0)) + prelude2_bias(name)


def hate_weight(name, np=3):
    """Extra draft denial value for cornerstone cards. Higher in 2p."""
    w = 0.0
    w += ENGINE_CORNERSTONES.get(name, 0)
    w += RUSH_CORNERSTONES.get(name, 0)
    w += VP_ENGINE_CARDS.get(name, 0)
    if w <= 0:
        return 0.0
    # 2p denial is critical; 5p denial is mild
    scale = {1: 0.3, 2: 1.0, 3: 0.7, 4: 0.45, 5: 0.35}.get(min(np, 5), 0.4)
    return w * scale


def is_income_fix(name):
    return name in INCOME_FIX

# --- Fan / non-core priors (see FAN_STRATEGY.md) ---
FAN_CORP_PRIOR = {
    # Community
    "Midas": 2,  # cash only; flexible opener/merger, not an engine
    "Athena": 3, "Aerotech": 2, "Agricola Inc": 1, "Curiosity II": 2,
    "Eris": 0, "Incite": 1, "Junk Ventures": 0, "Playwrights": 1,
    "Project Workshop": 1, "United Nations Mission One": -1,
    # Moon corps (stronger when Moon track required — adjusted in code)
    "Luna Trade Federation": 3, "Luna First Incorporated": 4,
    "Luna Hyperloop Corporation": 2, "Crescent Research Association": 3,
    "Intragen Sanctuary Headquarters": 2, "Nanotech Industries": 3,
    "The Darkside of The Moon Syndicate": 2, "The Grand Luna Capital Group": 2,
    "Tempest Consultancy": 2, "The Archaic Foundation Institute": 1,
    # Pathfinders / promo notables already partly in CORP_PRIOR
    "Pharmacy Union": 4, "Splice": 5, "Philares": 6, "Factorum": 3,
}

PRELUDE2_PRIOR = {
    "Space Lanes": 9, "Colony Trade Hub": 7, "Early Colonization": 6,
    "Old Mining Colony": 5, "Industrial Complex": 6, "Suitable Infrastructure": 5,
    "Nobel Prize": 6, "Focused Organization": 5, "Applied Science": 5,
    "Venus Contract": 5, "Venus L1 Shade": 4, "Atmospheric Enhancers": 4,
    "Corridors of Power": 5, "High Circles": 4, "Rise To Power": 4,
    "World Government Advisor": 5, "Board of Directors": 4,
    "Floating Trade Hub": 4, "Planetary Alliance": 3, "Soil Bacteria": 3,
    "Main Belt Asteroids": 3, "Terraforming Deal": 2, "Preservation Program": 1,
    "Project Eden": 1, "Recession": -2, "Venus Trade Hub": 3,
}

CEO_SELECT_PRIOR = {
    # Soft selection bias on top of ceo.select_value
    "Van Allen": 4, "Clarke": 5, "Greta": 3, "Faraday": 3, "Gordon": 2,
    "Naomi": 3, "Yvonne": 2, "Maria": 2, "Huan": 2, "Jansson": 1,
    "Asimov": 4, "Duncan": 2, "Floyd": 2, "Ulrich": 2, "Ingrid": 2,
    "Oscar": 2, "Petra": 2, "Zan": 1, "Apollo": 2, "Neil": 1,
    "Rogers": 2, "Quill": 2, "Will": 1, "Xu": 1, "Xavier": 2, "Karen": 2,
    "Bjorn": 1, "Ender": 0, "Stefan": -1, "HAL 9000": -2, "Lowell": 0,
    "Musk": 1, "Ryu": 0, "Tate": 1, "Shara": 1, "Caesar": 0, "Gaia": 1,
}

MOON_CARD_BIAS = 4.0  # raised after game 5 (was 2.5); moon VP dominated that table


def fan_corp_bias(name, np=3, moon_required=False):
    v = float(FAN_CORP_PRIOR.get(name, 0))
    if moon_required and name in FAN_CORP_PRIOR and (
        "Luna" in name or "Moon" in name or name.startswith("Crescent")
        or name.startswith("Nanotech") or name.startswith("Intragen")
        or name.startswith("Tempest") or "Archaic" in name
    ):
        v += 3.0
    return v


def prelude2_bias(name):
    return float(PRELUDE2_PRIOR.get(name, 0))


def ceo_select_bias(name):
    return float(CEO_SELECT_PRIOR.get(name, 0))
