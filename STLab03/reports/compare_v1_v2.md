| Chỉ số | v1 | v2 |
|---|---|---|
| executed | 79 | 79 |
| pass | 73 | 79 |
| fail | 6 | 0 |
| blocked | 0 | 0 |
| pass_rate_% | 92.4 | 100.0 |
| req_covered | 12/12 | 12/12 |
| line_cov_% | 100.0 | 100.0 |
| branch_cov_% | 100.0 | 100.0 |

| Test | REQ | Tên | v1 | v2 |
|---|---|---|---|---|
| TC-019 | REQ-02 | test_edge_hour_boundaries[60-1] | FAIL | PASS |
| TC-021 | REQ-02 | test_edge_hour_boundaries[120-2] | FAIL | PASS |
| TC-055 | REQ-06 | test_edge_debt_exactly_limit_is_rejected | FAIL | PASS |
| TC-067 | REQ-09 | test_negative_already_inside_keeps_occupied | FAIL | PASS |
| TC-077 | REQ-12 | test_positive_lost_ticket_adds_surcharge_to_revenue | FAIL | PASS |
| TC-078 | REQ-12 | test_edge_lost_ticket_with_capped_fee | FAIL | PASS |