from scripts.raster_roles import KEY, choose, tokens


def test_tokenization_ignores_numbers_and_preserves_compounds():
    assert tokens("Q3 2025, M&A activity $1.50") == {"m&a", "activity"}


def test_distinctive_page_or_abstain():
    pool = {1: (0.9, 0.4, 0.8), 2: (0.7, 0.6, 0.7)}
    assert choose(pool, "both", (0.5, 0.1)) is None
    assert choose(pool, "title", (0.5, 0.1)) == 1
    assert choose(pool, "body", (0.5, 0.1)) == 2
    assert sum(v is None for rows in KEY.values() for v in rows.values()) == 3


def test_candidate_must_prefer_this_query():
    from scripts.raster_roles import mutual

    scores = {10: {1: (0.92, 0.92, 0)}, 11: {1: (0.72, 0.75, 0)}}
    assert mutual(scores, 10, (0.5, 0.08)) == 1
    assert mutual(scores, 11, (0.5, 0.08)) is None
    assert mutual(scores, 10, (0.5, 0.08), omit=1) is None


def test_basis_is_required_even_for_close_matches():
    from scripts.raster_roles import basis

    assert basis(tokens("Share price")) != basis(tokens("Relative share price"))
    assert basis(tokens("Valuation benchmarking")) != basis(tokens("Operational benchmarking"))
    assert basis(tokens("DCF excluding NOL impact")) != basis(tokens("DCF plus NOLs"))
