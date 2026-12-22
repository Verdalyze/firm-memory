from scripts.reference_density import coverage, tsv_words


def test_empty_layer_is_different_from_unreadable_picture():
    assert coverage('Title','')["status"] == 'insufficient_ocr'
    assert coverage('Title', ' '.join(f'{i}.2x' for i in range(8)))["status"] == 'check_image'


def test_repeats_and_commas_are_not_extra_evidence():
    assert coverage('Title', '1,500.6x '*30)['ocr_distinct'] == 1
    values = '1,500.60x 28 60 72 88 90 95 99'
    assert coverage(values,values.replace(',',''))['status'] == 'no_count_warning'


def test_boundary_and_confidence():
    assert coverage('10 11 12 13', '10 11 12 13 14 15 16 17')['status'] == 'no_count_warning'
    assert coverage('10 11 12', '10 11 12 13 14 15 16 17')['status'] == 'check_image'
    assert tsv_words('level\tconf\ttext\n5\t64.9\t11\n5\t65\t12\n') == '12'


def test_changed_image_does_not_trigger_ocr(tmp_path):
    import pytest
    from scripts.reference_density import audit
    (tmp_path/'1.jpg').write_bytes(b'different')
    with pytest.raises(ValueError, match="changed"):
        list(audit(tmp_path, dict(targets=[1], pages=[dict(number=1, image='1.jpg', sha256='wrong')])))
