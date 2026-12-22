# STLab03 – Unit Testing & Assertions (EduParking)

Nguyễn Vĩ Trí – 21110418 – 23TTH

| | v1 (`parking_app_v1.py`, chưa sửa) | v2 (`parking_app.py`) |
|---|---|---|
| Test thực thi | 79 | 79 |
| PASS / FAIL / BLOCKED | 73 / 6 / 0 | 79 / 0 / 0 |
| Line / branch coverage | 100% / 100% | 100% / 100% |
| req_covered | 12/12 | 12/12 |

45 hàm test (13 positive, 16 negative, 16 edge), 11 hàm parametrize, 4 defect (DEF-01..04), mutation score 10/11 (M8 là mutant tương đương).

## Cấu trúc (theo khung Test Report mẫu của thầy)
```
parking_app_v1.py        v1 gốc (không sửa trước Test Report lần 1)
parking_app.py           v2 đã sửa 4 lỗi
test_functions.py        REQ-01..05 (hàm thuần): lớp TestReq01PlateFormat ... TestReq05Occupancy
test_parking.py          REQ-06..12 (ParkingLot, setup_method): TestReq06CanEnter ... TestReq12LostTicket
test_problem_solving.py  test cho Part 3
test_report.py           read_results (FAIL/BLOCKED), summarize, xuất test_execution.csv, test_report.xlsx, chart.png, dashboard.html
run_all.py               chạy v1 & v2 -> reports/v1, reports/v2, so sánh
mutants.py               11 mutant trên v2 -> mutants/result.json
demos3.py                bằng chứng Part 3 (3.4, 3.5, 3.8)
reports/v1, reports/v2   mỗi bản 8 file: junit.xml, pytest_log.txt, coverage.json, pytest_report.html,
                         test_execution.csv, test_report.xlsx, chart.png, dashboard.html
```
## Chạy từ môi trường sạch
```bash
pip install -r requirements.txt
python run_all.py          # v1 (copy parking_app_v1.py thành parking_app.py trong thư mục tạm) + v2 -> reports/v1, reports/v2
python -m pytest -q --tb=line -rf --junitxml=reports/v2/junit.xml --html=reports/v2/pytest_report.html --self-contained-html \
  --cov=parking_app --cov-branch --cov-report=json:reports/v2/coverage.json test_functions.py test_parking.py
python test_report.py reports/v2 "EduParking v2"
python mutants.py && python demos3.py
```
Ghi chú: `test_report.py` được dựng lại theo định dạng file mẫu EduLibrary của thầy (thầy chưa gửi file gốc).
