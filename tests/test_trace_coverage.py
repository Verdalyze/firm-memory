import pytest

pytest.importorskip("PIL")
from PIL import Image, ImageDraw

from scripts.trace_coverage import measure, masks, compare


def test_tolerance_in_reference_pixels_and_reverse_precision():
    actual = {(2, 0), (8, 1), (10, 9)}
    expected = {(0, 0), (5, 1)}
    result = measure(expected, actual)
    assert result["recall"] == 0.5
    assert result["precision"] == pytest.approx(1 / 3)
    assert measure(expected, set())["recall"] == 0
    assert measure(expected, set())["precision"] is None


def test_antialias_and_darkening_do_not_confuse_series():
    image = Image.new("RGB", (6, 1))
    image.putdata([(51, 102, 255), (255, 230, 130), (32, 100, 69), (90, 90, 90),
                   (249, 250, 255), (0, 0, 0)])
    assert masks(image) == [{(0, 0)}, {(1, 0)}, {(2, 0)}]


def test_aligned_axes_and_straight_chord_control():
    image = Image.new("RGB", (71, 71), "white")
    ImageDraw.Draw(image).line([(5, 5), (35, 5), (35, 65), (65, 65)], "royalblue", 3)
    crop = (5, 5, 65, 65)
    enlarged = image.resize((142, 142), Image.Resampling.NEAREST)
    result = compare(image, enlarged, [crop], [(10, 10, 131, 131)])[0]
    assert result["precision"] == result["recall"] == 1
    chord = Image.new("RGB", image.size, "white")
    ImageDraw.Draw(chord).line([(5, 5), (65, 65)], "royalblue", 3)
    result = compare(image, chord, [crop], [crop])[0]
    assert result["precision"] < .4 and result["recall"] < .4
