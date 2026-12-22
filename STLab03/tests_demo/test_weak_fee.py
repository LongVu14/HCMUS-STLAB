import parking_app as app
def test_positive_fee_small():
    assert app.parking_fee("MOTORBIKE", 5) == 7_000
def test_negative_vehicle():
    try:
        app.parking_fee("X", 1)
    except ValueError:
        pass
def test_negative_hours():
    try:
        app.parking_fee("CAR", 0)
    except ValueError:
        pass
