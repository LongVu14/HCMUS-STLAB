# Defect summary (chi tiết trong PDF mục 6)
| ID | REQ | Hàm / dòng v1 | Test FAIL | Severity |
|---|---|---|---|---|
| DEF-01 | REQ-02 | parked_hours: `minutes // 60 + 1` | TestReq02 edge_hour_boundaries[60-1], [120-2] | Major / P1 |
| DEF-02 | REQ-06 | can_enter: `<= DEBT_LIMIT` (phải `<`) | TestReq06 edge_debt_exactly_limit_is_rejected | Major / P2 |
| DEF-03 | REQ-09 | check_in: `occupied += 1` trước kiểm tra ALREADY_INSIDE | TestReq09 negative_already_inside_keeps_occupied | Critical / P1 |
| DEF-04 | REQ-12 | check_out: `revenue += fee` trước phụ thu mất vé | TestReq12 positive_lost_ticket..._revenue, edge_lost_ticket_with_capped_fee | Major / P1 |
