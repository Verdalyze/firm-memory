import pytest

from scripts.label_readback import align_rows
from scripts.r07_readback import assign


def sample():
    entries = []
    words = []
    for i, (label, amount) in enumerate([("Year", "2025"), ("Net profit", "3"), ("Sales", "5")]):
        for j, value in enumerate([label, amount]):
            entries.append(
                (
                    "value" if j else "label",
                    label,
                    "2025",
                    value,
                    (j * 0.5, i * 0.15, (j + 1) * 0.5, (i + 1) * 0.15),
                )
            )
            for k, word in enumerate(value.split()):
                words.append((j * 0.5 + 0.1 + k * 0.1, i * 0.22 + 0.08, word))
    return entries, words


def mismatches(entries, words):
    return [(v, seen) for kind, _, _, v, seen in assign(entries, words) if kind != "label" and v != seen]


def test_drift_and_swapped_numbers():
    entries, words = sample()
    assert mismatches(entries, words)
    assert not mismatches(align_rows(entries, words), words)
    words[4], words[6] = (*words[4][:2], "5"), (*words[6][:2], "3")
    assert mismatches(align_rows(entries, words), words) == [("3", "5"), ("5", "3")]


@pytest.mark.parametrize("bad", ["absent", "duplicate", "reordered"])
def test_unreliable_labels(bad):
    entries, words = sample()
    if bad == "absent":
        words.pop(2)
    if bad == "duplicate":
        words.append((0.1, 0.85, "Sales"))
    if bad == "reordered":
        words[5] = (0.1, 0.18, "Sales")
    with pytest.raises(ValueError):
        align_rows(entries, words)
