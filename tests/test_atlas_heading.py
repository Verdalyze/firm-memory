from scripts.atlas_heading import clean_heading


def test_remove_repeated_labels_and_keep_subject():
    assert clean_heading('1 Confidential, Preliminary & Highly Illustrative for Discussion Purposes\nPublic Peers') == 'Public Peers'
    assert clean_heading('– Preliminary Working Draft – – Highly Confidential –5Overview of terms') == 'Overview of terms'
    assert clean_heading('PRIVILEGED & CONFIDENTIAL PRELIMINARY DRAFT SUBJECT TO DUE DILIGENCE & SUBSTANTIAL REVISION Funding') == 'Funding'
    assert clean_heading('Preliminary, Illustrative Draft – for reference only and subject to material change DCF') == 'DCF'


def test_palette_needs_both_anchors():
    prefix = '3 0:0:0 110:110:110 Brand Colors A. 10:11:12 '
    assert clean_heading(prefix + 'Theme Colors Primary Sequence Secondary Shade Net debt') == 'Net debt'
    assert 'Brand Colors' in clean_heading(prefix + 'No terminator')


def test_preserve_numbers_qualifiers_and_industry_titles():
    for original in ['16.5. Valuation', '10% premium', '2026 Revenue', '100 million estimate',
                     'Investment banking revenue', 'Preliminary findings', 'Confidentiality obligations',
                     '3D Printing', 'Income statement – for discussion purposes only']:
        assert clean_heading(original) == original
