from scripts.table_export import issues


def test_wrong_label_or_sign_is_an_issue():
    rows = [('label','Index','', 'Net debt', 'Net equity'),
            ('value','Index','2025','(3.0)','3.0')]
    assert issues(rows)==[1,2]


def test_whitespace_is_immaterial_but_decimal_is_not():
    assert issues([('value','','','£ 3.50','£3.50'), ('value','','','3.50','350')])==[2]


def test_populating_blank_cells_and_lost_years():
    assert issues([('value','','','','0'), ('year','','','2025E','')])==[1,2]
