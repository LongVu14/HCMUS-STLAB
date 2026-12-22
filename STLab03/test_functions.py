"""Unit test cho các hàm thuần của EduParking (REQ-01..REQ-05). Expected suy ra từ requirement, không chép từ code.
Tên: class TestReqNN..., hàm test_positive_/test_negative_/test_edge_...; mỗi test theo AAA.
"""
from datetime import datetime, timedelta
import pytest
import parking_app as app

IN = datetime(2026, 1, 5, 8, 0)                      # hằng bất biến, dùng chung an toàn
after = lambda **kw: IN + timedelta(**kw)


# ---------------------------------------------------------------- REQ-01 biển số
class TestReq01PlateFormat:
    def test_positive_valid_plate(self):
        # Arrange
        plate = "59A-12345"
        # Act
        result = app.is_valid_plate(plate)
        # Assert
        assert result is True

    @pytest.mark.parametrize("plate", ["59a-12345", "5A-12345", "59A12345", "59A-1234", "59A-123456",
                                       "", "AB-12345", "59AA-12345", " 59A-12345", "59A-12345\n"])
    def test_negative_invalid_plate_format(self, plate):
        assert not app.is_valid_plate(plate)

    @pytest.mark.parametrize("plate", ["00A-00000", "99Z-99999"])
    def test_edge_extreme_valid_plates(self, plate):
        assert app.is_valid_plate(plate) is True


# ---------------------------------------------------------------- REQ-02 giờ gửi
class TestReq02ParkedHours:
    @pytest.mark.parametrize("minutes, expected", [(30, 1), (90, 2), (150, 3)])
    def test_positive_round_up_hours(self, minutes, expected):
        assert app.parked_hours(IN, after(minutes=minutes)) == expected

    @pytest.mark.parametrize("minutes, expected", [(0, 1), (1, 1), (60, 1), (61, 2), (120, 2), (121, 3)])
    def test_edge_hour_boundaries(self, minutes, expected):
        assert app.parked_hours(IN, after(minutes=minutes)) == expected

    def test_edge_seconds_round_up(self):
        assert app.parked_hours(IN, after(minutes=60, seconds=1)) == 2     # 60 phút 1 giây => 2 giờ
        assert app.parked_hours(IN, after(minutes=59, seconds=59)) == 1

    def test_negative_time_out_before_time_in(self):
        with pytest.raises(ValueError, match="INVALID_TIME"):
            app.parked_hours(IN, IN - timedelta(minutes=1))


# ---------------------------------------------------------------- REQ-03 MOTORBIKE
class TestReq03MotorbikeFee:
    @pytest.mark.parametrize("hours, expected", [(1, 5_000), (2, 5_000), (10, 17_000), (24, 30_000)])
    def test_positive_motorbike_fee(self, hours, expected):
        assert app.parking_fee("MOTORBIKE", hours) == expected

    @pytest.mark.parametrize("hours, expected", [(4, 5_000), (5, 7_000), (16, 29_000), (17, 30_000), (18, 30_000)])
    def test_edge_motorbike_package_and_cap(self, hours, expected):
        assert app.parking_fee("MOTORBIKE", hours) == expected

    @pytest.mark.parametrize("hours", [0, -1, 0.5])
    def test_negative_motorbike_invalid_hours(self, hours):
        with pytest.raises(ValueError, match="INVALID_HOURS"):
            app.parking_fee("MOTORBIKE", hours)


# ---------------------------------------------------------------- REQ-04 CAR
class TestReq04CarFee:
    @pytest.mark.parametrize("hours, expected", [(1, 20_000), (3, 30_000), (10, 100_000), (30, 200_000)])
    def test_positive_car_fee(self, hours, expected):
        assert app.parking_fee("CAR", hours) == expected

    @pytest.mark.parametrize("hours, expected", [(2, 20_000), (20, 200_000), (21, 200_000)])
    def test_edge_car_package_and_cap(self, hours, expected):
        assert app.parking_fee("CAR", hours) == expected

    @pytest.mark.parametrize("vehicle", ["TRUCK", "car", ""])
    def test_negative_fee_invalid_vehicle(self, vehicle):
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            app.parking_fee(vehicle, 1)

    def test_negative_check_in_invalid_vehicle(self):
        lot = app.ParkingLot(5)
        with pytest.raises(ValueError, match="INVALID_VEHICLE"):
            lot.check_in("59A-12345", "TRUCK", IN)
        assert lot.occupied == 0 and lot.inside == {}


# ---------------------------------------------------------------- REQ-05 tỉ lệ lấp đầy
class TestReq05Occupancy:
    def test_positive_occupancy_one_third(self):
        assert app.occupancy_rate(1, 3) == pytest.approx(33.3333, rel=1e-4)

    def test_edge_empty_lot(self):
        assert app.occupancy_rate(0, 10) == 0

    def test_edge_full_lot(self):
        assert app.occupancy_rate(10, 10) == pytest.approx(100.0)

    @pytest.mark.parametrize("capacity", [0, -5])
    def test_negative_invalid_capacity(self, capacity):
        with pytest.raises(ValueError, match="INVALID_CAPACITY"):
            app.occupancy_rate(1, capacity)
