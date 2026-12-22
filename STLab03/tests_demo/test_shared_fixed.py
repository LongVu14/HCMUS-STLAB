import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import datetime
from parking_app import ParkingLot
IN = datetime(2026, 1, 5, 8, 0)

class TestLot:                       # ĐÚNG: setup_method tạo ParkingLot mới trước MỖI test
    def setup_method(self):
        self.lot = ParkingLot(1)
    def test_positive_check_in(self):
        self.lot.check_in("59A-11111", "CAR", IN)
        assert self.lot.occupied == 1
    def test_positive_lot_starts_empty(self):
        assert self.lot.occupied == 0
