from pathlib import Path


ROADMAP = Path("docs/mechanical/mechanical-blocker-roadmap-v1.md")


def test_roadmap_preserves_blocked_release_gates():
    text = ROADMAP.read_text(encoding="utf-8")
    for required in (
        "`ROB-02`, `MOB-01`, `VEH-04` and P1 remain blocked",
        "structural analysis as design evidence",
        "fabrication/manufacturing release",
        "loaded lift or movement",
        "0/17 observations",
        "independent review",
        "physical validation",
    ):
        assert required in text


def test_roadmap_has_ordered_packages_and_traceable_register_fields():
    text = ROADMAP.read_text(encoding="utf-8")
    assert "| 0 | Freeze candidate and configuration |" in text
    assert "| 9 | Integration and controls readiness |" in text
    for field in ("source/authority", "uncertainty", "acceptance criterion", "reviewer"):
        assert field in text


def test_roadmap_rejects_assumption_promotion_and_proxy_claims():
    text = ROADMAP.read_text(encoding="utf-8")
    assert "A value without provenance must remain unverified." in text
    assert "Never fill a missing field with a historical value" in text
    assert "not physical validation" in text
