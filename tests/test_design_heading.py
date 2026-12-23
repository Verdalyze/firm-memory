import json

from scripts.design_heading import choose, evidence, predict_role, support


def span(text="Sealed heading", x=12, y=37, width=290, pt=24, **options):
    return dict(text=text, origin=(x, y), bbox=(x,y-pt,x+width,y+1), font="MADEUP+UnitSans-Bold",
                size=pt, flags=16, color=0x243A65, alpha=255, char_flags=8) | options


def test_heading_visible_and_content_free():
    raw = [span("99999", x=2, y=54, pt=55), span(alpha=0, pt=70), span(char_flags=0, pt=68),
           span("EMPTY", y=510, pt=80), span(" ", y=40), span()]
    ev = evidence(raw, 800, 450)
    assert len(ev) == 2
    assert "Sealed" not in json.dumps(ev)
    original = choose(ev, letters=True)
    assert original["size"] == 24 and original["face"] == "UnitSans-Bold"
    assert original["color"] == "243A65" and original["bold"] and not original["italic"]
    assert original["x"] == 1.5 and original["y"] == round(100 * 37/450, 4)
    assert choose(ev)["size"] == 55
    assert choose([]) is None
    masked = evidence([span("Xxxxxx xxxxxxx")], 800, 450)
    assert choose(masked, letters=True) == original


def test_a_crowded_page_cannot_outvote_multiple_files():
    title = evidence([span()], 800, 450)[0]
    other = evidence([span("Big number", x=280, width=200, pt=32)], 800, 450)[0]
    pages = [[title, other], [title] * 9, [title], [other] * 50]
    cross = support(pages, 0)
    assert max(cross.values()) <= 1
    assert choose(pages[0], support=cross) == title
    assert not support([pages[0]], 0)


def test_moved_title_and_repeated_running_head_are_distinct():
    raw = [span(x=22, y=72, width=310, pt=25), span("Running head", y=14, pt=8)]
    ev = evidence(raw, 800, 450)
    assert choose(ev, letters=True, support=support([ev,ev,ev], 0))["y"] == 16
    assert not evidence([span("Private title", alpha=0)], 800, 450)


def test_role_prediction_uses_one_actual_heading_and_breaks_ties_toward_newest():
    a = evidence([span(pt=22)], 800, 450)[0]
    b = evidence([span(x=122,pt=23)], 800, 450)[0]
    history = [("2023Q1", a), ("2023Q2", a), ("2024Q2", a), ("2025Q3", a), ("2025Q4", b),
               ("2026Q1", None), ("2026Q2", b)]
    assert predict_role(history, "2026Q1", "all") == a
    assert predict_role(history, "2026Q1", "four") == b
    assert predict_role(history, "2026Q1", "latest") == b
    assert predict_role(history, "2023Q1", "four") is None
    assert predict_role(history, "2029Q1", "four") is None


def test_masked_text_and_rolling_replay():
    from scripts.design_heading import substitute, transfer
    replacements = substitute("CONFIDENTIAL Sale ①12, Éire 株式会社")
    assert "Sale" not in replacements and "CONFIDENTIAL" not in replacements
    assert "Éire" not in replacements and "株式会社" not in replacements
    sensitive = span("CONFIDENTIAL Sale ①12, Éire 株式会社")
    assert evidence([sensitive], 800, 450) == evidence([sensitive | {"text": replacements}], 800, 450)
    a, b = evidence([span(pt=22), span(pt=33)], 800, 450)
    def example(s, q, t, style):
        return dict(series=s, issue=q, task=t, styles={"both": style})
    rows = [example("bank", "2025Q3", "A", a), example("bank", "2025Q4", "B", b),
            example("other", "2025Q4", "A", b), example("bank", "2026Q1", "A", b)]
    prediction = transfer(rows, rows[-1])
    assert prediction["different"] == b and prediction["latest"] == prediction["all"] == a
    assert prediction["prior"] == ["2025Q3"]
    assert transfer(rows, rows[0])["latest"] is None
