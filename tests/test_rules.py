"""
Unit tests for core/rules.py.
Tests safety keyword urgency overrides (English, Tanglish, Tamil) and SLA calculations.
"""

from datetime import datetime

from core.rules import apply_urgency_safety_override, compute_sla_due_at, get_sla_label


def test_override_english_safety_keywords():
    # Even if AI predicts Low or Medium, safety hazards must become High
    urgency, overridden, kw = apply_urgency_safety_override(
        "Water is leaking near socket in corridor", "", "Medium"
    )
    assert urgency == "High"
    assert overridden is True
    assert kw is not None

    urgency2, overridden2, _ = apply_urgency_safety_override(
        "Broken glass near classroom door", "", "Low"
    )
    assert urgency2 == "High"
    assert overridden2 is True


def test_override_tanglish_and_tamil_keywords():
    # Tanglish hazard phrase must force High urgency
    urgency, overridden, kw = apply_urgency_safety_override(
        "Hostel bathroom switch la shock adikuthu", "", "Low"
    )
    assert urgency == "High"
    assert overridden is True
    assert kw in ("shock", "shock adikuthu")

    # Tamil script hazard keyword must force High urgency
    urgency_ta, overridden_ta, _ = apply_urgency_safety_override(
        "ஆய்வகத்தில் தீ மற்றும் புகை வருகிறது", "", "Medium"
    )
    assert urgency_ta == "High"
    assert overridden_ta is True


def test_override_from_ai_reasoning():
    # Safety keyword appearing in AI reasoning also triggers High urgency
    urgency, overridden, _ = apply_urgency_safety_override(
        "Problem with ceiling", "Noticeable structural crack on beam", "Medium"
    )
    assert urgency == "High"
    assert overridden is True


def test_no_override_for_normal_issues():
    urgency, overridden, kw = apply_urgency_safety_override(
        "Classroom fan is rotating slowly", "Standard fan maintenance", "Medium"
    )
    assert urgency == "Medium"
    assert overridden is False
    assert kw is None


def test_compute_sla_due_at():
    base = "2026-12-01T10:00:00"
    high_due = datetime.fromisoformat(compute_sla_due_at("High", base))
    med_due = datetime.fromisoformat(compute_sla_due_at("Medium", base))
    low_due = datetime.fromisoformat(compute_sla_due_at("Low", base))

    start = datetime.fromisoformat(base)
    assert (high_due - start).total_seconds() == 4 * 3600
    assert (med_due - start).total_seconds() == 48 * 3600
    assert (low_due - start).total_seconds() == 168 * 3600
    assert get_sla_label("High") == "4 hours"
