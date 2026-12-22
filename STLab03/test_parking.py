"""Unit test cho lớp ParkingLot có state (REQ-06..REQ-12). Expected suy ra từ requirement, không chép từ code.
Tên: class TestReqNN..., hàm test_positive_/test_negative_/test_edge_...; mỗi test theo AAA.
"""
from datetime import datetime, timedelta
import pytest
import parking_app as app

IN = datetime(2026, 1, 5, 8, 0)                      # hằng bất biến, dùng chung an toàn
after = lambda **kw: IN + timedelta(**kw)


# ---------------------------------------------------------------- REQ-06 điều kiện vào
class TestReq06CanEnter:
    def setup_method(self):
        self.lot = app.ParkingLot(5)

    def test_positive_normal_plate_can_enter(self):
        assert self.lot.can_enter("59A-12345") is True

    def test_positive_small_debt_can_enter(self):
        self.lot.debts["59A-12345"] = 99_999
        assert self.lot.can_enter("59A-12345")

    def test_edge_debt_exactly_limit_is_rejected(self):
        self.lot.debts["59A-12345"] = 100_000
        assert not self.lot.can_enter("59A-12345")
        with pytest.raises(ValueError, match="NOT_ALLOWED"):
            self.lot.check_in("59A-12345", "CAR", IN)

    def test_negative_debt_above_limit(self):
        self.lot.debts["59A-12345"] = 100_001
        assert self.lot.can_enter("59A-12345") is False

    def test_negative_blacklisted_plate(self):
        self.lot.blacklist.add("59A-12345")
        with pytest.raises(ValueError, match="NOT_ALLOWED"):
            self.lot.check_in("59A-12345", "CAR", IN)
        assert self.lot.occupied == 0 and "59A-12345" not in self.lot.inside

    def test_negative_invalid_plate_check_in(self):
        with pytest.raises(ValueError, match="NOT_ALLOWED"):
            self.lot.check_in("59a-12345", "CAR", IN)
        assert self.lot.occupied == 0


# ---------------------------------------------------------------- REQ-07 check-in thành công
class TestReq07CheckIn:
    def setup_method(self):
        self.lot = app.ParkingLot(5)

    def test_positive_check_in_records_vehicle(self):
        self.lot.check_in("59A-12345", "CAR", IN)
        assert self.lot.inside["59A-12345"] == ("CAR", IN)
        assert self.lot.occupied == 1

    def test_positive_two_vehicles_increase_count(self):
        self.lot.check_in("59A-12345", "CAR", IN)
        self.lot.check_in("59B-54321", "MOTORBIKE", IN)
        assert self.lot.occupied == 2
        assert len(self.lot.inside) == 2

    def test_edge_new_lot_starts_empty(self):
        assert self.lot.occupied == 0
        assert self.lot.inside == {}
        assert self.lot.revenue == 0


# ---------------------------------------------------------------- REQ-08 bãi đầy
class TestReq08LotFull:
    def setup_method(self):
        self.lot = app.ParkingLot(1)
        self.lot.check_in("59A-11111", "CAR", IN)

    def test_negative_lot_full_raises(self):
        with pytest.raises(ValueError, match="LOT_FULL"):
            self.lot.check_in("59B-22222", "CAR", IN)

    def test_negative_lot_full_state_unchanged(self):
        with pytest.raises(ValueError):
            self.lot.check_in("59B-22222", "CAR", IN)
        assert self.lot.occupied == 1
        assert "59B-22222" not in self.lot.inside
        assert list(self.lot.inside) == ["59A-11111"]

    def test_edge_last_free_slot_is_allowed(self):
        lot = app.ParkingLot(2)
        lot.check_in("59A-11111", "CAR", IN)
        lot.check_in("59B-22222", "CAR", IN)          # chỗ cuối cùng
        assert lot.occupied == 2

    def test_edge_zero_capacity_lot_is_always_full(self):
        lot = app.ParkingLot(0)
        with pytest.raises(ValueError, match="LOT_FULL"):
            lot.check_in("59A-11111", "CAR", IN)


# ---------------------------------------------------------------- REQ-09 xe đã ở trong bãi
class TestReq09AlreadyInside:
    def setup_method(self):
        self.lot = app.ParkingLot(3)
        self.lot.check_in("59A-11111", "CAR", IN)

    def test_negative_already_inside_raises(self):
        with pytest.raises(ValueError, match="ALREADY_INSIDE"):
            self.lot.check_in("59A-11111", "CAR", after(minutes=5))

    def test_negative_already_inside_keeps_occupied(self):
        with pytest.raises(ValueError):
            self.lot.check_in("59A-11111", "CAR", after(minutes=5))
        assert self.lot.occupied == 1
        assert self.lot.inside["59A-11111"] == ("CAR", IN)          # giờ vào cũ không bị ghi đè

    def test_edge_can_re_enter_after_check_out(self):
        self.lot.check_out("59A-11111", after(hours=1))
        self.lot.check_in("59A-11111", "CAR", after(hours=2))
        assert self.lot.occupied == 1


# ---------------------------------------------------------------- REQ-10 check-out
class TestReq10CheckOut:
    def setup_method(self):
        self.lot = app.ParkingLot(5)

    def test_positive_check_out_returns_fee_and_clears_state(self):
        self.lot.check_in("59A-11111", "CAR", IN)
        fee = self.lot.check_out("59A-11111", after(hours=3, minutes=30))     # 3,5 giờ -> 4 giờ
        assert fee == 40_000
        assert self.lot.occupied == 0
        assert "59A-11111" not in self.lot.inside
        assert self.lot.revenue == 40_000

    def test_positive_revenue_accumulates(self):
        self.lot.check_in("59A-11111", "CAR", IN)
        self.lot.check_in("59B-22222", "MOTORBIKE", IN)
        self.lot.check_out("59A-11111", after(hours=2, minutes=30))   # 2,5 giờ -> 3 giờ ô tô = 30.000
        self.lot.check_out("59B-22222", after(minutes=30))       # 1 giờ xe máy = 5.000
        assert self.lot.revenue == 35_000

    def test_edge_exact_hour_charged_one_hour(self):
        self.lot.check_in("59B-22222", "MOTORBIKE", IN)
        assert self.lot.check_out("59B-22222", after(minutes=60)) == 5_000

    def test_negative_invalid_time_keeps_state(self):
        self.lot.check_in("59A-11111", "CAR", IN)
        with pytest.raises(ValueError, match="INVALID_TIME"):
            self.lot.check_out("59A-11111", IN - timedelta(minutes=1))
        assert "59A-11111" in self.lot.inside and self.lot.occupied == 1 and self.lot.revenue == 0


# ---------------------------------------------------------------- REQ-11 check-out xe lạ
class TestReq11NotInside:
    def setup_method(self):
        self.lot = app.ParkingLot(3)

    def test_negative_unknown_plate(self):
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out("59A-99999", after(hours=1))

    def test_negative_unknown_plate_state_unchanged(self):
        with pytest.raises(ValueError):
            self.lot.check_out("59A-99999", after(hours=1))
        assert self.lot.occupied == 0 and self.lot.revenue == 0

    def test_edge_second_check_out_of_same_plate(self):
        self.lot.check_in("59A-11111", "CAR", IN)
        self.lot.check_out("59A-11111", after(hours=1))
        with pytest.raises(ValueError, match="NOT_INSIDE"):
            self.lot.check_out("59A-11111", after(hours=2))


# ---------------------------------------------------------------- REQ-12 mất vé
class TestReq12LostTicket:
    def setup_method(self):
        self.lot = app.ParkingLot(3)
        self.lot.check_in("59A-11111", "CAR", IN)

    def test_positive_lost_ticket_adds_surcharge_to_fee(self):
        assert self.lot.check_out("59A-11111", after(hours=1), lost_ticket=True) == 70_000    # 20.000 + 50.000

    def test_positive_lost_ticket_adds_surcharge_to_revenue(self):
        self.lot.check_out("59A-11111", after(hours=1), lost_ticket=True)
        assert self.lot.revenue == 70_000

    def test_edge_lost_ticket_with_capped_fee(self):
        self.lot.check_out("59A-11111", after(hours=40), lost_ticket=True)
        assert self.lot.revenue == 250_000                      # trần 200.000 + phụ thu 50.000

    def test_edge_default_is_no_surcharge(self):
        assert self.lot.check_out("59A-11111", after(hours=1)) == 20_000
        assert self.lot.revenue == 20_000
