"""
Promise and Denial analysis engine — produces EVIDENCE for the AI layer.

Two outputs per topic, both evidence (not predictions):

1. Activation score (frozen 3-layer model, AGENTS.md):
       CSL Direct-House Support 0–3 + Dasha Permission 0–3 + Sig Quality 0–2
       → scaled to 10; zero dasha coverage caps at 4.0, any dark house at 6.0.

2. Verdict label (VERDICTS) — a band of the activation score, so the label can
   never contradict the number:
       STRONG   ≥ 8.0     ACTIVE ≥ 6.5     MODERATE ≥ 5.0
       MIXED    ≥ 4.0     WEAK   <  4.0
   The dark-house cap (6.0) keeps any topic with a dark house at MODERATE or below.

Dasha Permission counts every L1–L4 significator link; Sig Quality counts L1–L3.

"Delayed" is NOT a label — delay is an interpretation (Saturn, 8/12 links,
dasha sequence) the AI layer makes from the evidence.
"""
from __future__ import annotations

from typing import Optional
from schemas.event_houses import EVENT_HOUSES, DENIAL_HOUSES, TOPIC_LABELS

VERDICTS = ("STRONG", "ACTIVE", "MODERATE", "MIXED", "WEAK")
VERDICT_BANDS: tuple[tuple[float, str], ...] = (
    (8.0, "STRONG"), (6.5, "ACTIVE"), (5.0, "MODERATE"), (4.0, "MIXED"), (0.0, "WEAK"),
)
DASHA_MAX_LEVEL = 4


def verdict_for_score(pct10: float) -> str:
    for threshold, label in VERDICT_BANDS:
        if pct10 >= threshold:
            return label
    return "WEAK"

# Manifestation map: topic → [(min score/10, ranked manifestations)], highest tier first.
MANIFESTATION_MAP: dict[str, list[tuple[float, list[str]]]] = {
    "career": [
        (7.5, ["Significant role advancement or high-responsibility assignment",
               "Job change to a stronger position"]),
        (4.5, ["Increased recognition / visibility",
               "Leadership or project ownership opportunity",
               "Performance evaluation milestone"]),
        (0.0, ["Career networking or skill-building phase",
               "Minor role adjustment", "Background career movement"]),
    ],
    "promotion": [
        (7.5, ["Possible theme: title / compensation change if not already confirmed",
               "Possible theme: fast-track advancement in current organisation"]),
        (4.5, ["Possible theme: expanded brief or authority in the current role",
               "Possible theme: recognition without assuming a pending title change"]),
        (0.0, ["Possible theme: recognition / groundwork only — not a confirmed milestone",
               "Background career movement"]),
    ],
}

# When promotion is already announced / effective — assess aftermath, not pending event.
POST_PROMOTION_MANIFESTATION_MAP: dict[str, list[tuple[float, list[str]]]] = {
    "promotion": [
        (7.5, [
            "Implementation of the announced role settling as intended",
            "Decision-making authority and accountability matching the new designation",
            "Salary, bonus or benefits revision aligning with the announced change",
        ]),
        (4.5, [
            "Additional responsibilities and workload absorbing into the new role",
            "Management support and sponsorship for the designation",
            "Team / reporting-line changes taking practical effect",
        ]),
        (0.0, [
            "Post-announcement settling — assess authority, pay and implementation separately",
            "Further progression beyond the confirmed milestone not yet separately evidenced",
        ]),
    ],
    "career": [
        (7.5, [
            "Consolidation of the confirmed role with clear authority in practice",
            "Successful delivery under the new designation",
            "Further career progression beyond the confirmed promotion",
        ]),
        (4.5, [
            "Workload and responsibility ramp after the announcement",
            "Stakeholder / management support during role transition",
            "Reporting-line and team adjustments",
        ]),
        (0.0, [
            "Settling period after the confirmed promotion",
            "Routine delivery — major further move not separately evidenced",
        ]),
    ],
}

MANIFESTATION_MAP.update({
    "job_change": [
        (7.5, ["Successful job change to new organisation",
               "High-profile offer and transition"]),
        (4.5, ["Active job search yielding strong leads",
               "Internal transfer or lateral move"]),
        (0.0, ["Exploring options — concrete change not yet supported",
               "Restlessness without clear opening"]),
    ],
    "business": [
        (7.5, ["Business expansion or a strong trading period",
               "New venture, outlet, or partnership agreement"]),
        (4.5, ["Steady trade with improving margins",
               "Groundwork for expansion or new clients"]),
        (0.0, ["Business maintenance phase — growth not yet strongly supported"]),
    ],
    "marriage": [
        (7.5, ["Possible theme: marriage / formal commitment (category only, not a guarantee)"]),
        (4.5, ["Possible theme: relationship deepening toward commitment",
               "Possible theme: family introduction or approval discussions"]),
        (0.0, ["Relationship formation theme — marriage timing not strongly supported",
               "Social / meeting opportunities"]),
    ],
    "relationship": [
        (7.5, ["Possible theme: deeper emotional commitment or reunion"]),
        (4.5, ["Possible theme: reconnection or meaningful romantic meeting"]),
        (0.0, ["Social interactions, light connections",
               "Introspective or detached phase"]),
    ],
    "children": [
        (7.5, ["Possible theme: parental milestone (not a prediction of pregnancy/childbirth)"]),
        (4.5, ["Possible theme: family planning or parenting responsibility increase"]),
        (0.0, ["Background children/family theme — timing not strongly supported"]),
    ],
    "property": [
        (7.5, ["Possible theme: property purchase, construction, or major acquisition"]),
        (4.5, ["Possible theme: property search, loan process, or negotiation"]),
        (0.0, ["Property interest in background — acquisition not strongly supported"]),
    ],
    "travel": [
        (7.5, ["Significant domestic or international travel",
               "Purposeful journey with concrete outcomes"]),
        (4.5, ["Short travel or business trip", "Travel planning materialising"]),
        (0.0, ["Restlessness without confirmed travel window"]),
    ],
    "travel_home": [
        (7.5, ["Journey home or family travel window",
               "Family gathering requiring travel"]),
        (4.5, ["Short visit home or family-related trip under discussion"]),
        (0.0, ["Home/family travel theme in background"]),
    ],
    "foreign_settlement": [
        (7.5, ["Possible theme: relocation abroad or long-term foreign assignment"]),
        (4.5, ["Possible theme: visa / immigration process or foreign opportunity"]),
        (0.0, ["Foreign interest in background — settlement not strongly supported"]),
    ],
    "wealth": [
        (7.5, ["Significant income increase, windfall, or investment gain"]),
        (4.5, ["Steady financial improvement, bonus, or savings milestone"]),
        (0.0, ["Modest financial movement — major wealth event not indicated"]),
    ],
    "expenses": [
        (7.5, ["Heavy outflow window — travel, family, or investment spending",
               "Large planned or unplanned expenditure"]),
        (4.5, ["Above-normal spending; budget buffer advisable"]),
        (0.0, ["Routine expenditure"]),
    ],
    "education": [
        (7.5, ["Major educational milestone, qualification, or admission"]),
        (4.5, ["Ongoing study with positive progression"]),
        (0.0, ["Learning phase without major credential event"]),
    ],
    "health": [
        (7.5, ["Possible theme: stronger vitality and recovery support (not a medical outcome)"]),
        (4.5, ["Possible theme: stress management and steady self-care"]),
        (0.0, ["Possible theme: lower vitality — rest and gentle routine; not a diagnosis"]),
    ],
    "spirituality": [
        (7.5, ["Deep spiritual breakthrough, pilgrimage, or initiation"]),
        (4.5, ["Active spiritual practice, study, or retreat"]),
        (0.0, ["Spiritual background theme"]),
    ],
})


def _rank_manifestations(
    topic: str,
    score_pct10: float,
    dark_houses: list[int],
    *,
    promotion_confirmed: bool = False,
) -> list[str]:
    """
    Return an ordered list of evidence themes (not predictions).

    When promotion is confirmed, career/promotion use POST_PROMOTION maps so the
    report never frames the announced promotion as still pending.

    When critical houses are dark (not activated by either CSL or dasha):
    - "Strong" tier items are demoted to conditional
    - "Moderate" tier items become the primary recommendations
    This enforces the Reality Check Rule: Dasha = Permission.
    """
    if promotion_confirmed and topic in POST_PROMOTION_MANIFESTATION_MAP:
        tiers = POST_PROMOTION_MANIFESTATION_MAP[topic]
    else:
        tiers = MANIFESTATION_MAP.get(topic, [])
    if not tiers:
        return ["Refer to natal chart for topic-specific timing"]

    # Select tier by score
    primary_items: list[str] = []
    for threshold, items in tiers:
        if score_pct10 >= threshold:
            primary_items = list(items)
            break
    if not primary_items:
        primary_items = tiers[-1][1] if tiers else []

    if not dark_houses:
        return primary_items

    # Dark houses exist — demotion logic
    # Find the moderate tier (second tier)
    moderate_items: list[str] = []
    strong_items: list[str] = []
    if len(tiers) >= 1:
        strong_items = list(tiers[0][1])
    if len(tiers) >= 2:
        moderate_items = list(tiers[1][1])

    h_str = ", ".join(f"H{h}" for h in dark_houses)

    def _dark_note() -> str:
        # Promotion H2 is compensation/financial — never a pending-title claim.
        if topic == "promotion" and 2 in dark_houses:
            others = [h for h in dark_houses if h != 2]
            note = (
                "Note: H2 not activated by current dasha — this limitation concerns "
                "financial realization (salary revision, bonus, benefits), assessed "
                "separately from the title/designation. It does not question an "
                "already-announced promotion, designation or effective date."
            )
            if others:
                note += (
                    f" Other dark houses in this topic: "
                    f"{', '.join(f'H{h}' for h in others)}."
                )
            return note
        if promotion_confirmed and topic in ("promotion", "career"):
            return (
                f"Note: {h_str} not activated by current dasha — technical observation "
                "for pay/benefits or related houses; not evidence that the announced "
                "title change is pending."
            )
        return (
            f"Note: {h_str} not activated by current dasha — "
            "full theme support may need an additional sub-period trigger."
        )

    if score_pct10 >= 7.5:
        result = list(moderate_items)
        result += [f"[Conditional — requires {h_str} activation] {item}"
                   for item in strong_items[:2]]
        result.append(_dark_note())
        return result

    result = list(primary_items)
    result.append(_dark_note())
    return result


def _signified_houses_for_planet(
    planet: str,
    significators: Optional[dict],
    strength_map: dict,
) -> list[int]:
    """
    Sole house list for CSL Direct-House Support.

    Prefer locked natal significators[planet].signified_houses.
    Fall back to strength_map keys only when significators are absent.
    """
    if significators:
        block = significators.get(planet) or {}
        houses = block.get("signified_houses")
        if houses is not None:
            return sorted(int(h) for h in houses)
    return sorted(int(h) for h in strength_map.get(planet, {}).keys())


def _csl_direct_house_support(
    csl_planet: str,
    house_num: int,
    significators: Optional[dict],
    strength_map: dict,
) -> dict:
    """
    Layer 1 — CSL Direct-House Support (simplified scoring test):

        CSL planet → natal.significators[CSL].signified_houses
                  → contains house_num?

    This is NOT full classical KP promise — only direct-house membership.
    """
    sig_houses = _signified_houses_for_planet(csl_planet, significators, strength_map)
    if house_num in sig_houses:
        info = strength_map.get(csl_planet, {}).get(house_num, {})
        return {
            "csl_direct_support": True,
            "csl_promise":        True,  # alias for older consumers
            "csl_level":          info.get("level"),
            "csl_level_label":    info.get("level_label"),
            "csl_signified_houses": sig_houses,
        }
    return {
        "csl_direct_support": False,
        "csl_promise":        False,
        "csl_level":          None,
        "csl_level_label":    None,
        "csl_signified_houses": sig_houses,
    }


def _csl_denies(csl_planet: str, denial_houses: list[int], strength_map: dict) -> list[int]:
    """Return which denial_houses the CSL planet signifies."""
    csl_houses = strength_map.get(csl_planet, {})
    return [h for h in denial_houses if h in csl_houses]


def _active_dasha_alignment(
    dasha_lords: list[str],
    primary_houses: list[int],
    strength_map: dict,
    max_level: int = DASHA_MAX_LEVEL,
) -> tuple[list[str], list[str]]:
    """
    Check which active dasha lords (MD, AD, PD) signify primary_houses.
    Returns (supporting, non_supporting).
    """
    supporting, non_supporting = [], []
    for lord in dasha_lords:
        lord_houses = strength_map.get(lord, {})
        aligned = any(h in lord_houses and lord_houses[h]["level"] <= max_level
                      for h in primary_houses)
        (supporting if aligned else non_supporting).append(lord)
    return supporting, non_supporting


def compute_promise_denial(
    topic: str,
    planets: dict,
    houses: dict,
    cuspal_sublords: dict,
    strength_map: dict,
    active_md: str,
    active_ad: str,
    active_pd: str,
    significators: Optional[dict] = None,
    confirmed_milestones: Optional[list[str]] = None,
) -> dict:
    """
    Compute promise/denial verdict for a single topic.

    Parameters
    ----------
    topic           : One of the keys in EVENT_HOUSES (e.g. "career")
    planets         : natal_ref.json 'planets'
    houses          : natal_ref.json 'houses'
    cuspal_sublords : natal_ref.json 'cuspal_sublords' (str keys "1"–"12")
    strength_map    : Output of significator_strength.compute_significator_strength()
    active_md/ad/pd : Current dasha lord strings
    significators   : Locked natal significators dict — REQUIRED for CSL
                      Direct-House Support (uses signified_houses only)
    confirmed_milestones : Optional facts (e.g. promotion_announced) that switch
                      manifestation framing — never chart math.
    """
    from schemas.client_facts import promotion_is_confirmed

    primary_houses = EVENT_HOUSES.get(topic, [])
    denial_houses  = DENIAL_HOUSES.get(topic, [])
    topic_label    = TOPIC_LABELS.get(topic, topic.title())
    promo_confirmed = promotion_is_confirmed(
        {"confirmed_milestones": confirmed_milestones or []}
    )

    if not primary_houses:
        return {
            "topic": topic,
            "topic_label": topic_label,
            "verdict": "WEAK",
            "supporting_evidence": ["Unknown topic — no house mapping available"],
            "conflicting_evidence": [],
            "dasha_alignment": "",
            "csl_verdict": "",
            "primary_houses": [],
        }

    supporting_evidence: list[str] = []
    conflicting_evidence: list[str] = []

    # --- CSL Direct-House Support for EACH primary house ---
    csl_analyses: list[dict] = []
    csl_verdict_str = ""
    csl_support_houses: list[int] = []

    for h_num in primary_houses:
        h_str = str(h_num)
        csl = cuspal_sublords.get(h_str, "")
        if not csl:
            csl_analyses.append({
                "house":              h_num,
                "csl":                "—",
                "csl_direct_support": False,
                "csl_promise":        False,
                "csl_level":          None,
                "csl_signified_houses": [],
                "supports":           [],
                "denies":             [],
                "note":               f"H{h_num} → CSL unavailable — Direct CSL support: NO",
                "pdf_line":           f"H{h_num} → — → Direct CSL: NO",
            })
            conflicting_evidence.append(f"H{h_num} CSL not available")
            continue

        support = _csl_direct_house_support(csl, h_num, significators, strength_map)
        csl_ok    = support["csl_direct_support"]
        csl_level = support["csl_level"]
        sig_houses = support["csl_signified_houses"]
        h_deny    = _csl_denies(csl, denial_houses, strength_map)

        if csl_ok:
            csl_support_houses.append(h_num)
            note = (
                f"H{h_num} → {csl} → Direct CSL support: YES"
                + (f" (L{csl_level})" if csl_level else "")
            )
            supporting_evidence.append(note)
            if h_deny:
                conflicting_evidence.append(
                    f"H{h_num} CSL {csl} also signifies denial {h_deny}"
                )
        elif h_deny:
            note = (
                f"H{h_num} → {csl} → Direct CSL support: NO "
                f"(sigs {sig_houses}; denial {h_deny})"
            )
            conflicting_evidence.append(note)
        else:
            note = (
                f"H{h_num} → {csl} → Direct CSL support: NO "
                f"(sigs {sig_houses})"
            )
            conflicting_evidence.append(note)

        csl_analyses.append({
            "house":                h_num,
            "csl":                  csl,
            "csl_direct_support":   csl_ok,
            "csl_promise":          csl_ok,  # alias
            "csl_level":            csl_level,
            "csl_level_label":      support.get("csl_level_label"),
            "csl_signified_houses": sig_houses,
            "supports":             [h_num] if csl_ok else [],
            "denies":               h_deny,
            "note":                 note,
            "pdf_line": (
                f"H{h_num} → {csl} → Direct CSL: {'YES' if csl_ok else 'NO'}"
            ),
        })

    # Compact CSL verdict string for PDF display
    csl_verdict_str = "  |  ".join(a["note"] for a in csl_analyses)

    # --- Significator count across primary houses (L1–L3) ---
    strong_sigs: dict[str, int] = {}
    for pname, house_map in strength_map.items():
        for h, info in house_map.items():
            if h in primary_houses and info["level"] <= 3:
                existing = strong_sigs.get(pname)
                if existing is None or info["level"] < existing:
                    strong_sigs[pname] = info["level"]

    if strong_sigs:
        sig_str = ", ".join(f"{p}(L{v})" for p, v in sorted(strong_sigs.items(), key=lambda x: x[1]))
        supporting_evidence.append(f"Strong significators for {topic}: {sig_str}")
    else:
        conflicting_evidence.append(f"No strong (L1–L3) significators found for {topic}")

    # --- Check significators also strongly signify denial houses ---
    for pname in strong_sigs:
        denial_links = [h for h in denial_houses
                        if h in strength_map.get(pname, {})
                        and strength_map[pname][h]["level"] <= 2]
        if denial_links:
            conflicting_evidence.append(
                f"{pname} also strongly signifies denial houses {denial_links}"
            )

    # --- Dasha alignment: per-lord, per-house breakdown ---
    dasha_lords = [d for d in [active_md, active_ad, active_pd] if d]
    dasha_supporting, dasha_non = _active_dasha_alignment(dasha_lords, primary_houses, strength_map)

    # House-by-house coverage by the active dasha lords
    dasha_covered: set[int] = set()
    lord_detail_parts: list[str] = []
    for lord in dasha_lords:
        lord_houses_in_topic = [
            h for h in primary_houses
            if h in strength_map.get(lord, {})
            and strength_map[lord][h]["level"] <= DASHA_MAX_LEVEL
        ]
        if lord_houses_in_topic:
            lord_detail_parts.append(f"{lord}→H{','.join(str(h) for h in lord_houses_in_topic)}")
            dasha_covered.update(lord_houses_in_topic)
        else:
            lord_detail_parts.append(f"{lord}→—")

    uncovered = [h for h in primary_houses if h not in dasha_covered]

    if dasha_supporting and not uncovered:
        dasha_alignment_str = (
            f"Dasha: all primary houses covered. "
            f"{' | '.join(lord_detail_parts)}"
        )
        supporting_evidence.append(dasha_alignment_str)
    elif dasha_supporting and uncovered:
        dasha_alignment_str = (
            f"Dasha: partial — {' | '.join(lord_detail_parts)}. "
            f"H{','.join(str(h) for h in uncovered)} not activated by current dasha lords."
        )
        supporting_evidence.append(f"Dasha lords aligned: {', '.join(dasha_supporting)}")
        conflicting_evidence.append(
            f"H{','.join(str(h) for h in uncovered)} not directly activated by MD/AD/PD"
        )
    elif dasha_non:
        dasha_alignment_str = (
            f"Dasha: no lord directly aligned. "
            f"{' | '.join(lord_detail_parts)}"
        )
        conflicting_evidence.append(dasha_alignment_str)
    else:
        dasha_alignment_str = "Dasha data unavailable"

    # --- Per-house activation matrix (before verdict + scoring) ---
    n_houses = len(primary_houses) or 1
    house_activation: dict[int, dict] = {}
    for h in primary_houses:
        analysis = next((a for a in csl_analyses if a["house"] == h), None)
        h_csl_ok   = bool(analysis and analysis.get("csl_direct_support", analysis.get("csl_promise")))
        h_dasha_ok = h in dasha_covered
        dasha_lords_for_h = [
            lord for lord in dasha_lords
            if h in strength_map.get(lord, {})
            and strength_map[lord][h]["level"] <= DASHA_MAX_LEVEL
        ]
        house_activation[h] = {
            "house":             h,
            "csl":               analysis.get("csl", "") if analysis else "",
            "csl_direct_support": h_csl_ok,
            "csl_promise":       h_csl_ok,
            "csl_level":         analysis.get("csl_level") if analysis else None,
            "csl_signified_houses": (
                analysis.get("csl_signified_houses", []) if analysis else []
            ),
            "dasha_permission":  h_dasha_ok,
            "dasha_lords":       dasha_lords_for_h,
            "csl_ok":            h_csl_ok,
            "dasha_ok":          h_dasha_ok,
            "pdf_audit": (
                f"H{h}: CSL {analysis.get('csl', '—') if analysis else '—'} "
                f"→ {'YES' if h_csl_ok else 'NO'}; "
                f"Dasha → {', '.join(dasha_lords_for_h) if dasha_lords_for_h else 'none'}"
            ),
        }

    csl_covered         = sum(1 for a in house_activation.values() if a["csl_ok"])
    dasha_covered_count = sum(1 for a in house_activation.values() if a["dasha_ok"])

    # --- Scoring ---
    csl_score   = round(csl_covered / n_houses * 3, 2)
    dasha_score = round(dasha_covered_count / n_houses * 3, 2)

    # Significator quality bonus (0-2)
    sig_bonus = 0
    for lvl in strong_sigs.values():
        sig_bonus += max(0, 4 - lvl)
    sig_bonus = min(2, sig_bonus)

    raw   = csl_score + dasha_score + sig_bonus   # 0–8
    pct10 = round(raw / 8 * 10, 1)

    # Dark houses: CSL fails AND Dasha fails for that specific house
    dark_houses = [h for h, a in house_activation.items()
                   if not a["csl_ok"] and not a["dasha_ok"]]

    # Gating caps — dasha is the permission layer
    if dasha_covered_count == 0:
        pct10 = min(pct10, 4.0)
    elif dark_houses:
        pct10 = min(pct10, 6.0)

    verdict = verdict_for_score(pct10)

    return {
        "topic":                topic,
        "topic_label":          topic_label,
        "primary_houses":       primary_houses,
        "csl_planet":           csl_analyses[0]["csl"] if csl_analyses else "",
        "csl_verdict":          csl_verdict_str,
        "csl_analyses":         csl_analyses,
        "verdict":              verdict,
        "supporting_evidence":  supporting_evidence,
        "conflicting_evidence": conflicting_evidence,
        "dasha_alignment":      dasha_alignment_str,
        "dasha_covered_houses": sorted(dasha_covered),
        "dasha_uncovered_houses": uncovered,
        "dark_houses":          dark_houses,
        "house_activation":     house_activation,
        "strong_significators": strong_sigs,
        "manifestations":       _rank_manifestations(
            topic, pct10, dark_houses, promotion_confirmed=promo_confirmed,
        ),
        "manifestation_mode": (
            "post_promotion_assessment" if promo_confirmed and topic in ("promotion", "career")
            else "standard"
        ),
        "score": {
            "pct10":        pct10,
            "csl_layer":    round(csl_score, 1),
            "dasha_layer":  round(dasha_score, 1),
            "sig_bonus":    sig_bonus,
            "rp_bonus":     0,   # RP is not a scoring layer (frozen model); kept for schema compatibility
            "dark_h":       dark_houses,
        },
    }


def compute_all_topics(
    planets: dict,
    houses: dict,
    cuspal_sublords: dict,
    strength_map: dict,
    active_md: str,
    active_ad: str,
    active_pd: str,
    topics: Optional[list[str]] = None,
    significators: Optional[dict] = None,
    confirmed_milestones: Optional[list[str]] = None,
) -> list[dict]:
    """
    Compute promise/denial for multiple topics.
    Defaults to main life topics if topics is None.

    Pass locked natal significators so CSL Direct-House Support uses
    signified_houses as the sole membership test.
    """
    if topics is None:
        from schemas.event_houses import ALL_TOPICS
        topics = list(ALL_TOPICS)
    return [
        compute_promise_denial(
            topic, planets, houses, cuspal_sublords, strength_map,
            active_md, active_ad, active_pd,
            significators=significators,
            confirmed_milestones=confirmed_milestones,
        )
        for topic in topics
    ]
