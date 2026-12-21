from scripts.typebench_faces import exact, family


def test_match():
    assert family("AAAAAA+Rubik-Bold") == "Rubik-Bold"
    assert exact("Liberation Sans", ["LiberationSans-Bold", "LiberationSans"])
    assert not exact("Helvetica Neue", ["Helvetica"])
    assert not exact("Arial", ["Arial", "LinuxLibertineG"])
    assert not exact("Roboto", ["RobotoCondensed"])
