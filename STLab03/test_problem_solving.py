"""Part 3 - các test thực thi được trên v2 (3.1, 3.2, 3.3, 3.6). Tên lớp KHÔNG bắt đầu bằng TestReq nên không lẫn vào traceability 12 REQ."""
import math
from datetime import datetime, timedelta
import pytest
import parking_app as app

IN = datetime(2026, 1, 5, 8, 0)


# ---- 3.1 miễn phí 15 phút đầu: tham chiếu cách tính MỚI (grace trước, trần sau) ----
def fee_with_grace(vehicle, minutes):
    if minutes <= 15: return 0                         # miễn phí nếu không quá 15 phút
    return app.parking_fee(vehicle, app.parked_hours(IN, IN + timedelta(minutes=minutes)))


class TestP31Grace:
    @pytest.mark.parametrize("minutes, expected", [(0, 0), (15, 0), (16, 5_000), (60, 5_000)])
    def test_edge_motorbike_grace_boundary(self, minutes, expected):
        assert fee_with_grace("MOTORBIKE", minutes) == expected

    def test_positive_grace_does_not_change_cap(self):
        assert fee_with_grace("CAR", 60 * 30) == 200_000


# ---- 3.2 biển số chữ thường: hai quyết định BA ----
class NormalizingLot(app.ParkingLot):
    """Quyết định B: chuẩn hoá về chữ hoa trước khi xử lý."""
    def check_in(self, plate, vehicle, time_in): return super().check_in(plate.upper(), vehicle, time_in)
    def check_out(self, plate, time_out, lost_ticket=False): return super().check_out(plate.upper(), time_out, lost_ticket)


class TestP32Lowercase:
    def test_negative_decision_a_strict_rejects_lowercase(self):          # v2 hiện tại = quyết định A
        lot = app.ParkingLot(2)
        with pytest.raises(ValueError, match="NOT_ALLOWED"):
            lot.check_in("59a-12345", "CAR", IN)
        assert lot.occupied == 0

    def test_positive_decision_b_normalizes_in_and_out(self):
        lot = NormalizingLot(2)
        lot.check_in("59a-12345", "CAR", IN)
        assert lot.check_out("59A-12345", IN + timedelta(hours=1)) == 20_000
        assert lot.occupied == 0


# ---- 3.3 giờ ra sai ----
class TestP33BadClock:
    def setup_method(self):
        self.lot = app.ParkingLot(3); self.lot.check_in("59A-11111", "CAR", IN)

    def test_negative_bad_time_keeps_vehicle_count_revenue(self):
        with pytest.raises(ValueError, match="INVALID_TIME"):
            self.lot.check_out("59A-11111", IN - timedelta(hours=1))
        assert "59A-11111" in self.lot.inside and self.lot.occupied == 1 and self.lot.revenue == 0

    def test_positive_retry_with_correct_time_succeeds(self):
        with pytest.raises(ValueError): self.lot.check_out("59A-11111", IN - timedelta(minutes=5))
        assert self.lot.check_out("59A-11111", IN + timedelta(hours=3)) == 30_000
        assert self.lot.occupied == 0 and self.lot.revenue == 30_000


# ---- 3.6 qua đêm nhiều ngày: trần theo lượt (v2) và trần theo ngày (tham chiếu) ----
def fee_cap_per_day(vehicle, hours):
    full_days, rest = divmod(hours, 24)
    cap = app.PRICE[vehicle][3]
    return full_days * cap + (app.parking_fee(vehicle, rest) if rest else 0)


class TestP36Overnight:
    def test_edge_cap_per_visit_72h_motorbike(self):               # hiểu A: trần theo lượt (hành vi v2)
        lot = app.ParkingLot(2); lot.check_in("59B-22222", "MOTORBIKE", IN)
        assert lot.check_out("59B-22222", IN + timedelta(hours=72)) == 30_000

    @pytest.mark.parametrize("hours, expected", [(24, 30_000), (48, 60_000), (72, 90_000), (26, 30_000 + 5_000)])
    def test_edge_cap_per_day_reference(self, hours, expected):    # hiểu B: trần theo ngày (cần đổi code nếu BA chọn)
        assert fee_cap_per_day("MOTORBIKE", hours) == expected
