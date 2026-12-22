from scripts.mask_pptx_boundary import trace


def test_hidden_titles_stay_out_of_approved_examples(tmp_path):
    hidden = trace(tmp_path, True, False, "fixture")
    for dest in ("prompt", "draft", "house_standard", "exemplars"):
        assert hidden[dest] == []
