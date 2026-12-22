from io import BytesIO
from zipfile import ZipFile

import pytest

from scripts.utz_ranges import geometry, render


def test_equal_scale_and_reference_median():
    assert geometry(450, 855)[1] - geometry(450, 855)[0] == pytest.approx(
        geometry(700, 1105)[1] - geometry(700, 1105)[0]
    )
    assert geometry(800, 1500, 1050)[2] == pytest.approx(geometry(1050, 1400)[0])


@pytest.mark.parametrize("values", [(400, 200), (900, 950, 700), (890, 2100), (850, 850)])
def test_invalid(values):
    with pytest.raises(ValueError):
        geometry(*values)


def test_complete_native_output():
    fp = BytesIO()
    render(fp)
    with ZipFile(fp) as z:
        data = z.read("ppt/slides/slide1.xml").decode()
    assert data.count('name="Range"') == 14
    assert data.count('name="Endpoint"') == 28
    assert data.count('name="Median"') == 2


def test_pdf_chart_labels_by_date_and_method(tmp_path):
    import shutil
    import subprocess

    from scripts.r07_readback import words

    if not all(shutil.which(c) for c in ("soffice", "pdftotext")):
        pytest.skip("PDF readback requires LibreOffice and Poppler")
    deck = tmp_path / "ranges.pptx"
    with deck.open("xb") as stream:
        render(stream)
    subprocess.run(
        [
            "soffice",
            f"-env:UserInstallation={(tmp_path / 'lo').as_uri()}",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(tmp_path),
            str(deck),
        ],
        check=True,
        timeout=60,
    )
    prices = [
        (960 * x, 540 * y, v)
        for x, y, v in words(deck, 1, 0)
        if v.startswith("$") and 130 < 960 * x < 561 and 540 * y < 479
    ]
    # Independent left-to-right transcription from the filed image, including the two medians.
    expected = {
        113: "7.05 14.10 7.21 14.25",
        154: "11.10 15.50 10.60 14.80",
        204: "7.65 12.10 7.85 11.45",
        254: "4.50 8.55 5.70 9.00",
        304: "10.25 13.25 10.15 13.15",
        354: "9.15 10.55 9.35 10.80",
        404: "6.78 14.67 6.78 14.67",
        438: "12.00 10.50",
        454: "8.50 15.00 8.00 15.00",
    }
    assert len(prices) == 34
    for row, values in expected.items():
        targets = values.split()
        for j, (left, right) in enumerate([(130, 338), (351, 559)]):
            n = len(targets) // 2
            assert [v for x, y, v in sorted(prices) if abs(y - row) < 5 and left < x < right] == [
                "$" + t for t in targets[j * n : (j + 1) * n]
            ]
