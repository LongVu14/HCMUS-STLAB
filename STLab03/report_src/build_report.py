import base64, csv, html, json, re, subprocess, sys, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
E = html.escape
rd = lambda p: list(csv.DictReader(open(ROOT / p, encoding='utf-8-sig')))
J = lambda p: json.load(open(ROOT / p))
r1, r2 = rd('reports/v1/test_execution.csv'), rd('reports/v2/test_execution.csv')
c1, c2 = J('reports/v1/coverage.json')['totals'], J('reports/v2/coverage.json')['totals']
mut = J('mutants/result.json'); p3 = J('reports/part3_demos.json')
cov = lambda t: (round(100 * t['covered_lines'] / t['num_statements'], 1), round(100 * t['covered_branches'] / t['num_branches'], 1))
def summ(rows):
    from collections import Counter; c = Counter(r['status'] for r in rows); k = Counter(r['type'] for r in rows)
    return c, k, len({r['requirement'] for r in rows if r['requirement'] != 'UNMAPPED'})
S1, K1, RC1 = summ(r1); S2, K2, RC2 = summ(r2)
img = lambda p: base64.b64encode(open(ROOT / p, 'rb').read()).decode()
def table(h, rows, cls=''): return f'<table class="{cls}"><tr>' + ''.join(f'<th>{E(x)}</th>' for x in h) + '</tr>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</table>'
def code(t, s, note=''): return f'<div class="term"><div class="bar">{E(t)}</div><pre>{E(s.strip(chr(10)))}</pre></div>' + (f'<p class="cap">{note}</p>' if note else '')
def sec(n, t): return f'<h2><span>{n}</span>{t}</h2>'
def snippet(path, start, n):
    L = open(ROOT / path, encoding='utf-8').read().split('\n'); i = next(k for k, l in enumerate(L) if start in l)
    return '\n'.join(f'{i + k + 1:>4}  {L[i + k]}' for k in range(n))
def raw(path, start, n):
    L = open(ROOT / path, encoding='utf-8').read().split('\n'); i = next(k for k, l in enumerate(L) if start in l); return '\n'.join(L[i:i + n])
bd = lambda s: f'<b class="{s}">{s}</b>'
st1 = {r['test_id']: r for r in r1}; st2 = {r['test_id']: r for r in r2}
fails = [r for r in r1 if r['status'] == 'FAIL']
out_v1 = open(ROOT / 'reports/v1/pytest_log.txt', encoding='utf-8').read(); out_v2 = open(ROOT / 'reports/v2/pytest_log.txt', encoding='utf-8').read()
tail = lambda s, n: '\n'.join(s.strip().split('\n')[-n:])

# ---------------- test data table (E02)
D = [
 ('REQ-01','positive','59A-12345','True','đúng 2 số + 1 chữ hoa + "-" + 5 số','is True'),
 ('REQ-01','negative','59a-12345; 5A-12345; 59A12345; 59A-1234; 59A-123456; ""; AB-12345; 59AA-12345; " 59A-12345"; "59A-12345\\n"','False','sai ít nhất một thành phần của NNL-NNNNN','not / is False (parametrize 10 giá trị)'),
 ('REQ-01','edge','00A-00000; 99Z-99999','True','biên của dải số và chữ: 00/99, A/Z, 00000/99999','is True (parametrize)'),
 ('REQ-02','positive','30; 90; 150 phút','1; 2; 3 giờ','làm tròn LÊN: 0,5→1; 1,5→2; 2,5→3','=='),
 ('REQ-02','edge','0, 1, 60, 61, 120, 121 phút','1, 1, 1, 2, 2, 3','"đúng 60 phút tính 1 giờ"; 60 phút + 1 giây → 2 giờ; tối thiểu 1 giờ','== (parametrize) + 2 test giây'),
 ('REQ-02','negative','giờ ra = giờ vào − 1 phút','ValueError INVALID_TIME','giờ ra trước giờ vào','pytest.raises(match)'),
 ('REQ-03','positive','MOTORBIKE 1, 2, 10, 24 giờ','5.000; 5.000; 17.000; 30.000','5.000 + (10−4)×2.000 = 17.000; 24 giờ: 5.000+20×2.000=45.000 → trần 30.000','== (parametrize)'),
 ('REQ-03','edge','4, 5, 16, 17, 18 giờ','5.000; 7.000; 29.000; 30.000; 30.000','4 = giờ cuối gói đầu; 5 = giờ thêm đầu tiên; 16 = 5.000+12×2.000 (sát trần); 17 = 31.000 → trần','== (parametrize)'),
 ('REQ-03','negative','hours = 0, −1, 0,5','ValueError INVALID_HOURS','số giờ < 1','pytest.raises(match) (parametrize)'),
 ('REQ-04','positive','CAR 1, 3, 10, 30 giờ','20.000; 30.000; 100.000; 200.000','20.000 + (3−2)×10.000 = 30.000; 10 giờ: 20.000+8×10.000','=='),
 ('REQ-04','edge','2, 20, 21 giờ','20.000; 200.000; 200.000','2 = hết gói đầu; 20 = 20.000+18×10.000 = đúng trần; 21 = 210.000 → trần','=='),
 ('REQ-04','negative','"TRUCK", "car", "" (fee); check_in("TRUCK")','ValueError INVALID_VEHICLE; occupied = 0','loại xe khác MOTORBIKE/CAR (phân biệt hoa/thường) kể cả khi check-in','pytest.raises(match) + state'),
 ('REQ-05','positive','occupied=1, capacity=3','33,3333','1/3×100','pytest.approx'),
 ('REQ-05','edge','0/10; 10/10','0; 100','bãi trống; bãi đầy','== ; approx'),
 ('REQ-05','negative','capacity = 0, −5','ValueError INVALID_CAPACITY','sức chứa ≤ 0','pytest.raises(match)'),
 ('REQ-06','positive','biển hợp lệ, nợ 0; nợ 99.999','can_enter = True','nợ DƯỚI 100.000 được vào','is True / assert'),
 ('REQ-06','edge','nợ đúng 100.000','False; check_in → NOT_ALLOWED','"DƯỚI" nghĩa là 100.000 chưa đủ điều kiện','not + raises'),
 ('REQ-06','negative','nợ 100.001; danh sách đen; biển chữ thường','False / NOT_ALLOWED, occupied = 0','vi phạm một trong ba điều kiện','is False + raises + state'),
 ('REQ-07','positive','check_in CAR 59A-12345; thêm xe thứ 2','inside[plate]=("CAR",IN); occupied 1 → 2','ghi nhận xe, số xe tăng 1','== (state)'),
 ('REQ-07','edge','bãi mới tạo','occupied 0; inside {}; revenue 0','trạng thái ban đầu','=='),
 ('REQ-08','negative','capacity=1, đã có 1 xe, vào thêm xe 2','LOT_FULL; occupied=1; xe 2 không có trong inside','bãi đầy, dữ liệu không đổi','raises + state (2 test riêng)'),
 ('REQ-08','edge','capacity=2 vào 2 xe; capacity=0','chỗ cuối vào được; capacity 0 → LOT_FULL','biên occupied = capacity−1 và capacity = 0','== / raises'),
 ('REQ-09','negative','check_in cùng biển lần 2 (giờ khác)','ALREADY_INSIDE; occupied=1; giờ vào cũ giữ nguyên','xe đang ở trong bãi; số xe không đổi','raises + state (2 test riêng)'),
 ('REQ-09','edge','check_out rồi check_in lại','thành công, occupied=1','sau khi ra không còn "đang ở trong"','=='),
 ('REQ-10','positive','CAR 3,5 giờ → 4 giờ','phí 40.000; occupied=0; xe bị xóa; revenue 40.000','20.000+(4−2)×10.000','== + state'),
 ('REQ-10','positive','CAR 2,5 giờ + MOTORBIKE 30 phút','revenue = 30.000 + 5.000 = 35.000','doanh thu CỘNG DỒN','== (state)'),
 ('REQ-10','edge/negative','MOTORBIKE đúng 60 phút; giờ ra < giờ vào','5.000; INVALID_TIME giữ nguyên state','60 phút = 1 giờ; lỗi không làm đổi state','== ; raises + state'),
 ('REQ-11','negative','check_out biển chưa vào; check_out lần 2','NOT_INSIDE; occupied=0; revenue=0','xe không có trong bãi','raises + state'),
 ('REQ-12','positive','CAR 1 giờ, lost_ticket=True','phí 70.000; revenue 70.000','20.000 + 50.000 vào CẢ phí và doanh thu','== (2 test)'),
 ('REQ-12','edge','CAR 40 giờ lost_ticket (trần); mặc định không mất vé','revenue 250.000; phí 20.000','trần 200.000 + phụ thu 50.000; mặc định không phụ thu','=='),
]
test_data = table(['REQ','Loại','Input','Expected','Suy ra từ requirement','Assertion'], [[a, b, E(c), E(d), E(e), E(f)] for a, b, c, d, e, f in D])
byreq = []
for i in range(1, 13):
    k = f'REQ-{i:02d}'; a = [r for r in r1 if r['requirement'] == k]; b = [r for r in r2 if r['requirement'] == k]
    byreq.append([k, len(a), sum(r['status'] == 'PASS' for r in a), sum(r['status'] == 'FAIL' for r in a), sum(r['status'] == 'PASS' for r in b), sum(r['status'] == 'FAIL' for r in b)])

# ---------------- defects
DEFS = [
 ('DEF-01', 'parked_hours làm tròn sai tại đúng 60/120 phút', 'REQ-02 (kéo theo REQ-03/04/10)', ['TestReq02::test_edge_hour_boundaries[60-1]', 'TestReq02::test_edge_hour_boundaries[120-2]'],
  'parked_hours(IN, IN+60 phút); parked_hours(IN, IN+120 phút)', 'Expected 1 và 2 giờ. Actual 2 và 3 giờ (assert 2 == 1; assert 3 == 2). Không đổi state vì là hàm thuần.',
  'parking_app_v1.py → parked_hours: <code>return minutes // 60 + 1</code> luôn cộng 1 nên mọi mốc tròn giờ bị tính thừa một giờ (công thức đúng là làm tròn LÊN = ceil).', 'Major / P1 — xảy ra ở mọi xe gửi đúng số giờ nguyên, thu thừa tiền khách hàng (xe máy 2 giờ vẫn 5.000 nhưng 4 giờ → 5 giờ = +2.000; ô tô +10.000).',
  '<code>return max(1, math.ceil(seconds / 3600))</code>. Chạy lại: TestReq02, TestReq03, TestReq04, TestReq10, TestReq12.'),
 ('DEF-02', 'Nợ đúng 100.000đ vẫn được vào bãi', 'REQ-06', ['TestReq06::test_edge_debt_exactly_limit_is_rejected'],
  'lot.debts["59A-12345"] = 100_000; lot.can_enter(...) / lot.check_in(...)', 'Expected False và NOT_ALLOWED. Actual can_enter = True (assert not True), check_in thành công.',
  'parking_app_v1.py → ParkingLot.can_enter: <code>self.debts.get(plate, 0) &lt;= DEBT_LIMIT</code>; requirement ghi "DƯỚI 100.000" nên phải dùng <code>&lt;</code>.', 'Major / P2 — lỗi biên của kiểm soát công nợ; chỉ ảnh hưởng xe nợ đúng 100.000 nhưng cho phép nợ vượt chính sách.',
  'Đổi <code>&lt;=</code> thành <code>&lt;</code>. Chạy lại TestReq06 (6 test) và TestReq07.'),
 ('DEF-03', 'Check-in trùng biển làm số xe tăng sai (rò occupied)', 'REQ-09', ['TestReq09::test_negative_already_inside_keeps_occupied'],
  'lot = ParkingLot(3); check_in("59A-11111","CAR",IN); check_in lần 2 (bắt ALREADY_INSIDE); đọc occupied', 'Expected occupied = 1. Actual 2 (assert 2 == 1); ngoại lệ ALREADY_INSIDE vẫn đúng nên test "raises" riêng PASS — chỉ test state mới bắt được.',
  'parking_app_v1.py → ParkingLot.check_in: <code>self.occupied += 1</code> nằm TRƯỚC khối <code>if plate in self.inside: raise</code>, nên mỗi lần bị từ chối vẫn tăng bộ đếm.', 'Critical / P1 — mỗi lần quét trùng làm bãi "đầy ảo" vĩnh viễn (bộ đếm lệch), dẫn tới từ chối khách thật (LOT_FULL).',
  'Chuyển <code>occupied += 1</code> xuống sau kiểm tra ALREADY_INSIDE. Chạy lại TestReq07, 08, 09, 10, 11.'),
 ('DEF-04', 'Phụ thu mất vé không vào doanh thu', 'REQ-12', ['TestReq12::test_positive_lost_ticket_adds_surcharge_to_revenue', 'TestReq12::test_edge_lost_ticket_with_capped_fee'],
  'CAR 1 giờ check_out(..., lost_ticket=True); CAR 40 giờ lost_ticket=True; đọc lot.revenue', 'Expected revenue 70.000 và 250.000. Actual 20.000 và 200.000 (phí trả về vẫn 70.000, chỉ doanh thu thiếu).',
  'parking_app_v1.py → ParkingLot.check_out: <code>self.revenue += fee</code> chạy TRƯỚC <code>fee += LOST_TICKET</code> nên phụ thu 50.000 không được cộng vào doanh thu.', 'Major / P1 — báo cáo doanh thu thấp hơn tiền thực thu mỗi lần mất vé.',
  'Đặt <code>revenue += fee</code> sau khi cộng phụ thu. Chạy lại TestReq10, TestReq12.'),
]
def_html = ''
for d in DEFS:
    def_html += f'<h3>{d[0]} — {d[1]}</h3>' + table(['Trường', 'Nội dung'], [['Trace', f'{d[2]}; test: ' + '; '.join(f'<code>{E(t)}</code>' for t in d[3])], ['Reproduce', E(d[4])], ['Expected vs Actual', d[5]], ['Root cause', d[6]], ['Severity / Priority', d[7]], ['Fix & Regression', d[8]]], 'kv')

# ---------------- part 3
def ps(title, why, fn, change, rows, exp, ev=''):
    return f'<h3>{title}</h3>' + table(['', ''], [['Nguyên nhân / risk', why], ['Hàm bị ảnh hưởng', fn], ['Thay đổi dự kiến', change]], 'kv') + table(['Test', 'Input', 'Expected'], rows) + f'<p><b>Expected &amp; evidence.</b> {exp}</p>' + (f'<p class="ev">{ev}</p>' if ev else '')
im = p3['3.5']['impacted_tests']
part3 = ''.join([
 ps('3.1 Miễn phí 15 phút đầu', 'Thêm một ngưỡng mới ở đầu bảng giá: ≤ 15 phút = 0đ. Rủi ro: lẫn với REQ-02 (tối thiểu 1 giờ) và REQ-03/04 (gói đầu), hoặc áp miễn phí sau khi đã tính trần.', '<code>parked_hours</code>/<code>parking_fee</code> hoặc một hàm mới tính theo phút; <code>check_out</code>', 'Kiểm tra miễn phí TRƯỚC (theo phút, không qua parked_hours), nếu quá 15 phút thì tính như cũ (làm tròn lên, gói đầu, rồi trần). REQ-02 cần sửa: "tối thiểu 1 giờ" chỉ áp dụng khi &gt; 15 phút.',
    [['TC-31-a', 'MOTORBIKE 0, 15 phút', '0đ'], ['TC-31-b', 'MOTORBIKE 16 phút', '5.000đ (1 giờ, gói đầu)'], ['TC-31-c', 'MOTORBIKE 60 phút', '5.000đ'], ['TC-31-d', 'CAR 30 giờ', '200.000đ (trần không đổi)']],
    'Biên mới: 15:00 (miễn phí) và 15:01 (tính 1 giờ). Thứ tự: miễn phí → làm tròn giờ → gói đầu/giờ thêm → trần.', 'Đã chạy trong <code>test_problem_solving.py::TestP31Grace</code> (hàm tham chiếu): 5/5 PASS.'),
 ps('3.2 Biển số gõ chữ thường', 'Requirement REQ-01 chỉ nói "chữ hoa" nên "59a-12345" là sai định dạng, nhưng chưa nói hệ thống có tự chuẩn hóa không. Nếu vào "59a-…" bị từ chối còn ra "59A-…" thì hai biển bị xem là khác nhau.', '<code>is_valid_plate</code>, <code>can_enter</code>, <code>check_in</code>, <code>check_out</code>', 'Phụ thuộc quyết định. <b>A</b> (nghiêm ngặt, v2 hiện tại): từ chối. <b>B</b> (chuẩn hóa): <code>plate.upper()</code> ở mọi cổng vào/ra.',
    [['TC-32-A', 'check_in("59a-12345")', 'NOT_ALLOWED; occupied = 0'], ['TC-32-B1', 'B: check_in("59a-12345") rồi check_out("59A-12345")', 'phí 20.000 (1 giờ CAR); occupied = 0']],
    '<b>Câu hỏi BA/PO:</b> (1) chữ thường là lỗi hay tự chuẩn hóa? (2) có chuẩn hóa khoảng trắng đầu/cuối không? (3) blacklist/nợ so khớp theo biển đã chuẩn hóa?', 'Đã chạy: TC-32-A PASS trên v2; TC-32-B1 PASS trên lớp NormalizingLot (minh họa thay đổi).'),
 ps('3.3 Check-out với giờ ra sai', 'Đồng hồ lệch làm giờ ra &lt; giờ vào. Nếu xóa xe hoặc trừ số xe trước khi tính phí, xe biến mất mà không thu tiền; doanh thu cũng có thể bị ghi sai.', '<code>parked_hours</code> (ném INVALID_TIME), <code>check_out</code> (thứ tự: tính phí trước, đổi state sau)', 'Không đổi code (v2 đã tính phí trước khi sửa state); giữ test chặn việc đổi thứ tự.',
    [['TC-33-1', 'check_out với giờ ra = giờ vào − 1 giờ', 'INVALID_TIME; xe vẫn trong inside; occupied = 1; revenue = 0'], ['TC-33-2', 'sau lỗi, check_out lại với giờ đúng (+3 giờ)', 'phí 30.000; occupied = 0; revenue 30.000']],
    'Cả ngoại lệ lẫn state (xe còn trong bãi, số xe, doanh thu) đều được kiểm.', 'Đã chạy trong <code>TestP33BadClock</code> và <code>TestReq10::test_negative_invalid_time_keeps_state</code>: PASS.'),
 ps('3.4 Test phụ thuộc thứ tự', 'State dùng chung (thuộc tính lớp, biến toàn cục, tệp) làm kết quả phụ thuộc thứ tự chạy; máy A chạy đúng thứ tự khai báo thì xanh, máy B đảo thứ tự thì đỏ.', 'Không phải hàm của ứng dụng mà là cách tạo <code>ParkingLot</code> trong test', 'Tạo ParkingLot mới trong <code>setup_method</code> cho mỗi test; tìm thủ phạm bằng cách chạy từng test riêng, đảo thứ tự, hoặc dùng bisect.',
    [['TC-34-1', 'Chạy test_check_in rồi test_starts_empty (lot dùng chung)', 'test thứ hai FAIL (occupied = 1)'], ['TC-34-2', 'Đảo thứ tự', 'cả hai PASS'], ['TC-34-3', 'Dùng setup_method', 'PASS ở mọi thứ tự']],
    'Test tốt phải PASS khi chạy riêng lẻ và ở mọi thứ tự.', f'Demo thật: lot dùng chung — thứ tự A,B: <code>{p3["3.4"]["bad_order_A_B"]}</code>; B,A: <code>{p3["3.4"]["bad_order_B_A"]}</code>. Dùng setup_method: <code>{p3["3.4"]["fixed_order_A_B"]}</code> và <code>{p3["3.4"]["fixed_order_B_A"]}</code>.'),
 ps('3.5 Đổi giá giữ xe CAR (25.000 / 2 giờ, trần 250.000)', 'Thay đổi bảng giá làm mọi expected tính theo giá cũ sai; còn rủi ro quên cập nhật tài liệu/test biên (trần mới đạt ở giờ thứ 25).', '<code>PRICE["CAR"]</code> (dữ liệu), <code>parking_fee</code>; gián tiếp <code>check_out</code>', 'Đổi hằng số; cập nhật REQ-04 và expected của các test CAR; thêm biên mới 24/25 giờ; chạy lại REQ-04, REQ-10, REQ-12.',
    [['TC-35-1', 'CAR 2 giờ', '25.000'], ['TC-35-2', 'CAR 24 giờ', '245.000 (25.000+22×10.000)'], ['TC-35-3', 'CAR 25 giờ', '250.000 (255.000 → trần)']],
    'Impact analysis chạy thật: đổi giá trên bản sao rồi chạy 79 test.', f'<b>{len(im)} test bị ảnh hưởng</b> ({p3["3.5"]["summary"]}): toàn bộ nhóm TestReq04 có giá CAR (7), TestReq10 (2) và TestReq12 (4). Các REQ không dùng giá CAR (01, 02, 03, 05, 06, 07, 08, 09, 11) không đổi → phạm vi regression thu hẹp.'),
 ps('3.6 Gửi xe qua đêm nhiều ngày', 'Requirement chỉ nói "mức trần", không nói trần tính theo lượt hay theo ngày. v2 hiện áp trần cho cả lượt (xe máy 72 giờ vẫn 30.000).', '<code>parking_fee</code> (và <code>check_out</code> nếu tính theo ngày)', 'Hiểu A: giữ nguyên. Hiểu B: <code>full_days×cap + fee(phần dư)</code>.',
    [['TC-36-A', 'MOTORBIKE 72 giờ (trần theo lượt)', '30.000'], ['TC-36-B1', 'MOTORBIKE 72 giờ (trần theo ngày)', '90.000'], ['TC-36-B2', 'MOTORBIKE 26 giờ (theo ngày)', '35.000 = 30.000 + 5.000'], ['TC-36-B3', 'MOTORBIKE 24 / 48 giờ (theo ngày)', '30.000 / 60.000']],
    '<b>Câu hỏi BA/PO:</b> (1) trần theo lượt hay theo ngày? (2) "ngày" là 24 giờ liên tục hay theo lịch (00:00)? (3) có giới hạn số ngày tối đa / xử lý xe bỏ quên?', 'Đã chạy trong <code>TestP36Overnight</code>: hiểu A PASS trên v2; hiểu B PASS trên hàm tham chiếu (cần đổi code nếu BA chọn B).'),
 ps('3.7 Report 100% PASS nhưng thiếu REQ', 'Pass rate chỉ đo trên test ĐÃ chạy; req_covered 9/12 nghĩa là 3 REQ chưa có test nào, nên "100%" không nói gì về chúng (ví dụ lỗi DEF-04 thuộc REQ-12 sẽ không bị phát hiện).', '<code>test_report.summarize</code> (req_covered, UNMAPPED), tiêu chí phát hành', 'Thêm điều kiện cổng phát hành thay vì chỉ nhìn pass rate.',
    [['TC-37-1', 'Bỏ toàn bộ test TestReq12 rồi chạy summarize', 'req_covered = 11/12 → cổng KHÔNG đạt'], ['TC-37-2', 'Thêm test có tên lớp sai (không có ReqNN)', 'UNMAPPED &gt; 0 → cổng KHÔNG đạt']],
    '<b>Không</b> được kết luận sẵn sàng phát hành. Tiêu chí đề xuất: req_covered = 12/12; UNMAPPED = 0; FAIL = 0 và BLOCKED = 0; mỗi REQ ≥ 2 test và có cả negative/edge; line ≥ 95%, branch ≥ 90%; mutation score ≥ 80%; mọi defect Critical/Major đã đóng.',
    f'Bài của em: req_covered {RC2}/12, UNMAPPED 0, v2 FAIL {S2["FAIL"]}, BLOCKED {S2["BLOCKED"]}, line {cov(c2)[0]}%, branch {cov(c2)[1]}%, mutation score 10/11.'),
 ps('3.8 Coverage 100% vẫn lọt lỗi', 'Coverage chỉ cho biết dòng/nhánh đã được CHẠY, không cho biết giá trị đã được KIỂM. Dòng <code>return min(fee, cap)</code> là một dòng; gọi nó với giờ nhỏ đã "phủ" 100% nhưng mutant bỏ trần vẫn qua.', '<code>parking_fee</code> (dòng <code>min(fee, cap)</code>)', 'Thêm test biên quanh mức trần: xe máy 17/18/24 giờ, ô tô 20/21/30 giờ; coverage không đổi nhưng mutant bị kill.',
    [['TC-38-1', 'MOTORBIKE 17 giờ', '30.000 (31.000 → trần)'], ['TC-38-2', 'MOTORBIKE 24 giờ', '30.000'], ['TC-38-3', 'CAR 21 giờ', '200.000']],
    'Mutant M1 (bỏ trần): bộ test yếu (3 test chỉ kiểm giờ nhỏ và lỗi) → <b>sống</b>; bộ test đầy đủ → <b>bị kill</b> bởi <code>test_positive_motorbike_fee[24-30000]</code>.',
    f'Đã chạy: line coverage của hàm parking_fee = {p3["3.8"]["parking_fee_line_coverage_%"]}% với bộ yếu; mutant M1 vs bộ yếu: <b>{p3["3.8"]["weak_suite_vs_M1"]}</b>; vs bộ đầy đủ: <b>{p3["3.8"]["strong_suite_vs_M1"]}</b>.'),
])

# ---------------- part 4
QA = [
 ('Test Pyramid', 'Ba tầng: Unit (đáy, nhiều nhất) – Integration/API (giữa) – UI/E2E (đỉnh, ít nhất). Unit test nhanh (79 test của em chạy 0,05 giây), rẻ, định vị lỗi chính xác theo hàm, còn UI test chậm, mong manh và khó tìm nguyên nhân.'),
 ('Ice-cream Cone', 'Mô hình ngược của pyramid: nhiều UI/manual test, ít unit test. Hậu quả: phản hồi chậm, tốn chi phí, test hay hỏng vì giao diện đổi, lỗi logic như DEF-01 chỉ phát hiện muộn.'),
 ('Unit / API / UI test', 'Unit: gọi thẳng <code>parking_fee("CAR", 3)</code>. API: gọi dịch vụ <code>POST /check-out</code> và kiểm phản hồi + DB. UI: thao tác màn hình quét vé rồi xem số tiền hiển thị. Càng lên cao càng nhiều thành phần cùng tham gia.'),
 ('Arrange–Act–Assert', 'Arrange: dựng dữ liệu (ParkingLot, giờ vào). Act: một hành động cần kiểm (check_out). Assert: so với expected. Một Act để khi FAIL biết ngay hành động nào gây lỗi, tên test mô tả một hành vi.'),
 ('Tên test tốt', 'Nêu ĐIỀU KIỆN và KẾT QUẢ: <code>test1</code> → <code>test_positive_motorbike_fee</code>; <code>test_ok</code> → <code>test_negative_lot_full_state_unchanged</code>. Đọc tên test FAIL là hiểu requirement nào vi phạm.'),
 ('Assertion FAIL thì các dòng sau?', 'Không chạy: assert ném AssertionError nên test dừng ngay. Vì vậy mỗi test nên kiểm một ý chính; với state, em tách test (ngoại lệ riêng, state riêng) để biết đủ các sai lệch.'),
 ('Vì sao không dùng == với float?', 'Float nhị phân sai số (0.1+0.2 ≠ 0.3), nên dùng <code>pytest.approx</code> (em dùng ở occupancy_rate 33,3333). Tiền nên dùng số nguyên đơn vị đồng (như PRICE trong EduParking) hoặc <code>Decimal</code>, không dùng float.'),
 ('pytest.raises có match', 'Không match chỉ kiểm có ValueError nào đó; match kiểm thông điệp (regex) như INVALID_HOURS. Không match thì sai loại lỗi (INVALID_VEHICLE thay vì INVALID_HOURS) vẫn PASS.'),
 ('assert x is True và assert x', '<code>assert x</code> kiểm truthy (1, "a", [1] cũng qua). <code>is True</code> chỉ chấp nhận đúng giá trị bool True. Với <code>is_valid_plate</code> trả bool, em dùng <code>is True</code> để bắt cả trường hợp hàm trả giá trị khác.'),
 ('Setup / teardown', 'setup_method chạy TRƯỚC mỗi test, teardown_method chạy SAU mỗi test, kể cả khi test FAIL (teardown vẫn chạy). Bài của em chỉ dùng setup_method (27 lần cho 27 test trong 7 lớp có state).'),
 ('Test isolation', 'Mỗi test không phụ thuộc trạng thái do test khác để lại. Dấu hiệu mất isolation: kết quả đổi khi đảo thứ tự, test chỉ đỏ khi chạy cả bộ, phải chạy theo thứ tự cố định (xem 3.4, code review D).'),
 ('Parametrize và vòng for', 'Parametrize tạo test độc lập cho từng bộ dữ liệu: báo cáo ra từng ca (<code>[60-1]</code>), một ca FAIL không chặn ca khác. Vòng for trong một test dừng ở lần sai đầu tiên và không biết dữ liệu nào sai.'),
 ('Positive / negative / edge với parking_fee', 'Positive: MOTORBIKE 10 giờ = 17.000. Negative: hours=0 → INVALID_HOURS, "TRUCK" → INVALID_VEHICLE. Edge: 4, 5, 16, 17 giờ (biên gói đầu và trần).'),
 ('BVA và EP', 'EP chia đầu vào thành lớp (hours &lt; 1, trong gói đầu, giờ thêm, đã chạm trần) và chọn 1 đại diện; BVA chọn giá trị sát biên của mỗi lớp (4/5, 16/17, 59/60/61 phút). Nhờ đó ít test mà vẫn bắt được lỗi biên như DEF-01, DEF-02.'),
 ('Vì sao kiểm state khi bị từ chối', 'Ngoại lệ đúng chưa chắc state đúng. DEF-03: check_in trùng biển vẫn ném ALREADY_INSIDE nhưng occupied tăng 1 → bộ đếm lệch. Chỉ test state mới phát hiện.'),
 ('Line và branch coverage', 'Line: tỉ lệ dòng được chạy. Branch: tỉ lệ nhánh rẽ (cả True và False của mỗi if) được chạy. Có thể đủ line nhưng thiếu branch (if không bao giờ sai). Bài: v2 line 100%, branch 100%.'),
 ('Coverage 100% có hết lỗi không?', 'Không. Mutant M1 (bỏ trần) vẫn sống với bộ test yếu dù parking_fee đạt 100% dòng (xem 3.8). Coverage đo "đã chạy", không đo "đã kiểm đúng".'),
 ('Mutant killed / tương đương', 'Killed: có test FAIL khi code bị đột biến. Mutant tương đương: đổi code nhưng hành vi không đổi nên không test nào phân biệt được — M8 (<code>&gt;=</code> → <code>==</code> ở LOT_FULL) vì occupied không bao giờ vượt capacity.'),
 ('FAIL do ứng dụng hay do test', 'Kiểm expected có đúng theo requirement không, chạy riêng test để loại bỏ state dùng chung, dò dòng code nghi vấn. Ví dụ: DEF-02 là lỗi app vì requirement nói "DƯỚI 100.000"; còn expected sai như copy công thức từ code (review C) là lỗi test.'),
 ('Nguyên tắc FIRST', 'Fast (79 test 0,05s), Isolated (setup_method, không biến dùng chung), Repeatable (giờ truyền vào, không dùng datetime.now), Self-validating (assert, không đọc log), Timely (viết test từ requirement trước khi sửa app, có report v1 trước khi fix).'),
]
qa = [[i + 1, E(q), a] for i, (q, a) in enumerate(QA)]
review = '''
<h3>A — Không bao giờ đỏ</h3><p>Nếu <code>parking_fee("TRUCK", 1)</code> KHÔNG ném lỗi thì khối <code>except</code> không chạy, <code>assert True</code> không được thực thi; test kết thúc không có assertion thất bại nên PASS. Viết lại:</p>''' + code('Viết lại', '''def test_negative_unknown_vehicle():
    with pytest.raises(ValueError, match="INVALID_VEHICLE"):
        parking_fee("TRUCK", 1)''') + '''
<h3>B — Hai lệnh trong pytest.raises</h3><p>Biển <code>"59A-1111"</code> chỉ có 4 chữ số nên <b>không hợp lệ</b>: lệnh check_in đầu tiên đã ném NOT_ALLOWED ngay trong khối raises, lệnh thứ hai không bao giờ chạy. Test PASS vì ném <code>ValueError</code> nào đó, không phải ALREADY_INSIDE. Viết lại: dùng biển hợp lệ, đặt lệnh đầu NGOÀI khối raises, dùng match và kiểm state.</p>''' + code('Viết lại', '''def test_negative_same_plate():
    lot = ParkingLot(2)
    lot.check_in("59A-11111", "CAR", IN)                  # Arrange: xe đã ở trong bãi
    with pytest.raises(ValueError, match="ALREADY_INSIDE"):
        lot.check_in("59A-11111", "CAR", IN)              # Act (duy nhất)
    assert lot.occupied == 1''') + '''
<h3>C — Expected chép lại code</h3><p>Expected dùng đúng công thức của code (<code>5_000 + max(0, hours-4)*2_000</code>) nên test luôn đúng khi code sai công thức (tautology) và không phát hiện lỗi nào. Expected phải suy ra từ requirement bằng giá trị cụ thể: 6 giờ → 5.000 + 2×2.000 = 9.000.</p>''' + code('Viết lại', '''@pytest.mark.parametrize("hours, expected", [(4, 5_000), (6, 9_000), (17, 30_000)])
def test_positive_motorbike_fee(hours, expected):
    assert parking_fee("MOTORBIKE", hours) == expected''') + f'''
<h3>D — Dùng chung dữ liệu</h3><p><code>lot</code> là thuộc tính lớp nên cả hai test dùng chung một ParkingLot. Chạy theo thứ tự khai báo: test 1 check_in (occupied = 1), test 2 mong occupied = 0 nhưng thấy 1 → <b>test 2 FAIL</b>. Đảo thứ tự thì cả hai PASS. Kết quả thật: thứ tự A,B → <code>{p3["3.4"]["bad_order_A_B"]}</code>; B,A → <code>{p3["3.4"]["bad_order_B_A"]}</code>. Sửa bằng setup_method:</p>''' + code('Viết lại', '''class TestLot:
    def setup_method(self):
        self.lot = ParkingLot(1)          # mới trước MỖI test'''
)
css = '''@page{size:A4;margin:16mm 14mm}body{font:10.3pt/1.5 "DejaVu Sans",Arial,sans-serif;color:#14233c}h1{color:#17385f;font-size:21pt;margin:0}h2{font-size:12.5pt;color:#17385f;border-bottom:2px solid #17385f;margin:22px 0 8px;padding-bottom:3px;page-break-after:avoid}
h2 span{display:inline-block;background:#17385f;color:#fff;border-radius:4px;padding:0 7px;margin-right:8px}h3{color:#1f4e79;font-size:10.8pt;margin:13px 0 4px;page-break-after:avoid}table{border-collapse:collapse;width:100%;margin:6px 0 10px;font-size:8.1pt}
td,th{border:1px solid #cbd5e1;padding:3px 5px;text-align:left;vertical-align:top}th{background:#e6edf6}tr{page-break-inside:avoid}.kv td:first-child{width:17%;font-weight:bold;background:#f5f8fc}.kv th{display:none}
.term{background:#0f172a;border-left:4px solid #3b82f6;margin:6px 0;page-break-inside:avoid}.bar{color:#93c5fd;font:8pt monospace;padding:3px 9px}pre{margin:0;padding:6px 10px;color:#e2e8f0;font:7.2pt/1.35 "DejaVu Sans Mono",monospace;white-space:pre-wrap;word-break:break-word}
.cap{font-size:8.4pt;color:#51627a;margin:2px 0 8px}code{font:8.5pt "DejaVu Sans Mono",monospace;background:#eef2f7;padding:0 3px}b.PASS{color:#15803d}b.FAIL{color:#dc2626}b.BLOCKED{color:#d97706}.ev{background:#eff6ff;border-left:3px solid #3b82f6;padding:5px 8px;font-size:9pt}
.note{background:#fffbeb;border:1px solid #fcd34d;padding:6px 9px;font-size:9pt;margin:8px 0}img{max-width:100%;border:1px solid #cbd5e1}.info td:first-child{width:24%;font-weight:bold;background:#f5f8fc}'''
mut_rows = [[m['id'], E(m['mutant']), f'<b class="{"PASS" if m["status"]=="killed" else "FAIL"}">{m["status"]}</b>', E(m['killed_by'] or '—')] for m in mut]
killed = sum(m['status'] == 'killed' for m in mut)
cmp_rows = [[n, a, b] for n, a, b in [('Tổng test', S1['PASS'] + S1['FAIL'] + S1['BLOCKED'], S2['PASS'] + S2['FAIL'] + S2['BLOCKED']), ('PASS', S1['PASS'], S2['PASS']), ('FAIL', S1['FAIL'], S2['FAIL']), ('BLOCKED', S1['BLOCKED'], S2['BLOCKED']), ('Pass rate', f"{100*S1['PASS']/len(r1):.1f}%", f"{100*S2['PASS']/len(r2):.1f}%"), ('req_covered', f'{RC1}/12', f'{RC2}/12'), ('Line coverage', f'{cov(c1)[0]}%', f'{cov(c2)[0]}%'), ('Branch coverage', f'{cov(c1)[1]}%', f'{cov(c2)[1]}%')]]
tree = '''STLab03_EduParking/
├── parking_app_v1.py       (v1 gốc, KHÔNG sửa trước report lần 1)
├── parking_app.py          (v2: đã sửa DEF-01..04)
├── test_functions.py       (REQ-01..05: hàm thuần, 5 lớp TestReqNN)
├── test_parking.py         (REQ-06..12: ParkingLot, setup_method)
├── test_problem_solving.py   pytest.ini
├── test_report.py  run_all.py  mutants.py  demos3.py
├── reports/v1  reports/v2  (mỗi bản 8 file theo khung mẫu của thầy)  reports/compare_v1_v2.md  mutants/result.json
├── 21110418_NguyenViTri_STLab03.ipynb  README.md  requirements.txt'''
GH = 'https://github.com/nken3821/Software-Testing-HCMUS'
TF = lambda: [l for f in ('test_functions.py','test_parking.py') for l in open(ROOT / f, encoding='utf-8')]
funcs = {k: sum(1 for l in TF() if re.match(rf'\s+def test_{k}_', l)) for k in ('positive', 'negative', 'edge')}
nfun = sum(funcs.values()); npar = sum(1 for l in TF() if 'parametrize' in l)
fail_table = [[E(r['test_id']), r['requirement'], E(r['message'])] for r in fails]
doc = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head><body>
<div style="color:#51627a;font-size:9pt">SOFTWARE TESTING • ASSIGNMENT</div><h1>STLab03 – Unit Testing &amp; Assertions</h1><div style="color:#51627a">EduParking | Requirement → Unit Test → Test Report → Defect → Regression</div>
{sec(1,'Thông tin sinh viên')}{table(['Mục','Nội dung'],[['Họ tên / MSSV / Lớp','Nguyễn Vĩ Trí / 21110418 / 23TTH'],['GitHub',f'<a href="{GH}">{GH}</a> (thư mục STLab03)'],['Quy mô',f'{nfun} hàm test ({funcs["positive"]} positive, {funcs["negative"]} negative, {funcs["edge"]} edge), {npar} hàm dùng parametrize, thực thi {len(r1)} ca; line {cov(c2)[0]}%, branch {cov(c2)[1]}%'],['v1 → v2',f'v1: {S1["PASS"]} PASS / {S1["FAIL"]} FAIL; 4 defect; v2: {S2["PASS"]} PASS / {S2["FAIL"]} FAIL; mutation score {killed}/{len(mut)}']],'info')}
{sec(2,'Tổng quan EduParking &amp; 12 requirement')}
<p>EduParking quản lý bãi xe: check-in, check-out, phí theo giờ (làm tròn lên), sức chứa cố định, danh sách đen và nợ. Gồm 4 hàm thuần (<code>is_valid_plate, parked_hours, parking_fee, occupancy_rate</code>) và lớp có state <code>ParkingLot</code> (occupied, inside, debts, blacklist, revenue). Thứ tự kiểm tra check-in: đủ điều kiện vào → loại xe → còn chỗ → chưa ở trong bãi. 12 requirement: REQ-01 định dạng biển; 02 làm tròn giờ; 03 phí MOTORBIKE; 04 phí CAR; 05 tỉ lệ lấp đầy; 06 điều kiện vào; 07 check-in thành công; 08 bãi đầy; 09 trùng xe; 10 check-out; 11 xe không có trong bãi; 12 mất vé.</p>
<div class="note"><b>Điểm chưa rõ trong requirement</b> (ghi lại ở bước 1): (a) "DƯỚI 100.000" — hiểu là &lt;, nợ đúng 100.000 bị chặn; (b) mức trần tính theo lượt hay theo ngày (3.6); (c) biển chữ thường có được chuẩn hóa không (3.2); (d) occupied &gt; capacity của REQ-05 chưa được quy định nên không test.</div>
{sec(3,'Bảng test data 12 REQ (E02)')}{test_data}
{sec(4,'Giải thích code test (E01, E03–E06)')}
<h3>E01 — Cấu trúc source</h3>{code('tree',tree)}
<h3>E03 — Một test theo AAA</h3>{code('test_functions.py · TestReq01PlateFormat.test_positive_valid_plate',raw('test_functions.py','def test_positive_valid_plate',8),'<b>Arrange</b>: chọn dữ liệu (biển hợp lệ). <b>Act</b>: gọi đúng một hàm cần kiểm. <b>Assert</b>: so với expected suy ra từ REQ-01 (<code>is True</code>). Expected viết sẵn trong test, không tính bằng code của ứng dụng.')}
<h3>E04 — Bốn loại assertion</h3>{code('Equality · Boolean · approx · raises(match)','# 1. Equality (REQ-03)\nassert app.parking_fee("MOTORBIKE", hours) == expected\n# 2. Boolean (REQ-01/06)\nassert app.is_valid_plate(plate) is True\nassert not self.lot.can_enter("59A-12345")\n# 3. pytest.approx (REQ-05, float)\nassert app.occupancy_rate(1, 3) == pytest.approx(33.3333, rel=1e-4)\n# 4. pytest.raises có match (REQ-02/03/04/05)\nwith pytest.raises(ValueError, match="INVALID_CAPACITY"):\n    app.occupancy_rate(1, capacity)','<code>match</code> bảo đảm đúng mã lỗi, không chỉ đúng loại ngoại lệ.')}
<h3>E05 — setup_method và isolation</h3>{code('test_parking.py · TestReq08',raw('test_parking.py','class TestReq08',9),'<code>setup_method</code> tạo <code>ParkingLot(1)</code> MỚI trước mỗi test nên không có biến dùng chung bị sửa. Bằng chứng: <code>pytest --setup-show</code> ghi nhận đúng <b>27 lần SETUP</b> cho 27 test của 7 lớp có state (file reports/setup_method_calls.txt).')}
<h3>E06 — Parametrize và output tương ứng</h3>{code('TestReq02 · parametrize + output',raw('test_functions.py','def test_edge_hour_boundaries',3).replace('    def','    @pytest.mark.parametrize("minutes, expected", [(0, 1), (1, 1), (60, 1), (61, 2), (120, 2), (121, 3)])\n    def',1)+'\n\n'+'\n'.join(l for l in open(ROOT / 'reports/pytest_v2_verbose.txt', encoding='utf-8').read().split('\n') if 'test_edge_hour_boundaries' in l),'Mỗi bộ dữ liệu là một test riêng có ID ở trong ngoặc vuông; một ca FAIL không chặn các ca khác (xem output v1 ở E07).')}
{sec(5,'Test Report v1 (E07, E08)')}
<h3>E07 — Output pytest lần 1 (parking_app_v1.py chưa sửa)</h3>{code('pytest -q (parking_app.py = bản v1 chưa sửa) → reports/v1/pytest_log.txt',tail(out_v1,18))}
<h3>E08 — Report v1: Summary, Traceability, biểu đồ</h3>
{table(['Chỉ số','Giá trị'],[['Total / PASS / FAIL / BLOCKED',f'{len(r1)} / {S1["PASS"]} / {S1["FAIL"]} / {S1["BLOCKED"]}'],['Pass rate',f'{100*S1["PASS"]/len(r1):.1f}%'],['req_covered / UNMAPPED',f'{RC1}/12 / 0'],['Loại test',E(json.dumps(K1))],['Coverage',f'line {cov(c1)[0]}%, branch {cov(c1)[1]}%']])}
<img src="data:image/png;base64,{img('reports/v1/chart.png')}" style="width:62%"><p class="cap">Biểu đồ reports/v1/chart.png (Excel, HTML, CSV, XML đủ trong thư mục reports/v1).</p>
<h3>Traceability REQ → test (v1 và v2)</h3>{table(['REQ','Số test','PASS v1','FAIL v1','PASS v2','FAIL v2'],byreq)}
{sec(6,'Defect report (E09)')}
<p>Mọi FAIL đều đã xác nhận là lỗi ứng dụng: expected suy ra từ requirement, tái hiện lại khi chạy riêng từng test, và v2 sau khi sửa app (không sửa test) cho toàn bộ PASS. 6 test FAIL của v1 quy về 4 defect:</p>
{table(['Test FAIL (v1)','REQ','Message pytest'],fail_table)}
{def_html}
<h3>Đoạn code nghi vấn (v1)</h3>{code('parking_app_v1.py',snippet('parking_app_v1.py','def parked_hours',5)+'\n...\n'+snippet('parking_app_v1.py','def can_enter',4)+'\n...\n'+snippet('parking_app_v1.py','def check_in',11)+'\n...\n'+snippet('parking_app_v1.py','def check_out',12))}
{sec(7,'Bản sửa, Test Report v2 và so sánh (E10)')}
<p>Chỉ sửa parking_app.py (v2); file test không đổi giữa hai lần chạy.</p>{code('diff v1 → v2','''- return minutes // 60 + 1                       + return max(1, math.ceil(seconds / 3600))
- self.debts.get(plate, 0) <= DEBT_LIMIT         + self.debts.get(plate, 0) < DEBT_LIMIT
- self.occupied += 1  (trước kiểm tra trùng)     + self.occupied += 1  (sau kiểm tra trùng)
- self.revenue += fee ; fee += LOST_TICKET       + fee += LOST_TICKET ; self.revenue += fee''')}
{code('Output pytest v2',tail(out_v2,6))}{table(['Chỉ số','v1','v2'],cmp_rows)}
{sec(8,'Coverage và mutant (E11)')}
<p>Coverage đạt cả hai ngưỡng (line ≥ 95%, branch ≥ 90%): v2 line {cov(c2)[0]}%, branch {cov(c2)[1]}%. Nhưng coverage chưa đủ, nên đo thêm mutant trên v2 (script mutants.py):</p>
{table(['ID','Mutant','Kết quả','Test kill'],mut_rows)}
<p><b>Mutation score {killed}/{len(mut)} = {100*killed//len(mut)}%.</b> M8 sống là <b>mutant tương đương</b>: đổi <code>occupied &gt;= capacity</code> thành <code>==</code> không đổi hành vi vì occupied không bao giờ vượt capacity (nếu DEF-03 chưa sửa thì khác). Cả 10 mutant còn lại bị kill, trong đó M2, M3, M4, M5 chính là bốn defect của v1 bị đưa lại.</p>
{sec(9,'Problem Solving (Phần 3)')}{part3}
{sec(10,'Interview &amp; code review (Phần 4)')}
<h3>Câu hỏi về code (2.2)</h3>{table(['Câu hỏi','Trả lời'],[['REQ-03: vì sao 4, 5, 16, 17 giờ là edge?','4 = giờ cuối cùng của gói đầu (5.000); 5 = giờ đầu tiên tính thêm (7.000); 16 = 5.000+12×2.000 = 29.000, sát trần mà chưa chạm; 17 = 31.000 bị cắt xuống 30.000. Mỗi cặp 4/5 và 16/17 nằm hai bên một ranh giới của công thức.'],['REQ-09: vì sao hai test riêng?','Test 1 kiểm ngoại lệ ALREADY_INSIDE, test 2 kiểm state (occupied = 1, giờ vào cũ giữ nguyên). v1 cho thấy lý do: test ngoại lệ PASS nhưng test state FAIL (assert 2 == 1, DEF-03). Gộp một test thì lỗi state bị che hoặc khó biết sai ở đâu.'],['setup_method chạy bao nhiêu lần?','27 lần cho 27 test của 7 lớp có state, mỗi test một lần (kể cả mỗi ca parametrize). Chứng minh: <code>pytest --setup-show</code> in 27 dòng SETUP (reports/setup_method_calls.txt).'],['read_results phân biệt FAIL và BLOCKED?','FAIL = phần tử &lt;failure&gt; trong JUnit XML (assertion sai). BLOCKED = &lt;error&gt; hoặc &lt;skipped&gt; (test không chạy tới assert, ví dụ lỗi trong setup_method hoặc import). Bài của em hiện BLOCKED = 0 ở cả v1 và v2; BLOCKED sẽ xuất hiện nếu setup_method sai (ví dụ <code>ParkingLot()</code> thiếu capacity).'],['pass rate và req_covered?','pass rate = PASS / tổng test × 100 (v1: 73/79 = 92,4%). req_covered = số REQ có ít nhất một test / 12 (bài: 12/12); test không map được REQ thì tính UNMAPPED (bài: 0).']])}
<h3>20 câu phỏng vấn</h3>{table(['#','Câu hỏi','Trả lời'],qa)}
<h3>4.1 Code interview</h3>{review}
{sec(11,'Tự đánh giá')}
{table(['Hạng mục','Trạng thái'],[['Hoàn thành',f'Đủ 12 REQ/không UNMAPPED; {nfun} hàm test; đủ 4 loại assertion; setup_method; {npar} hàm parametrize; line {cov(c2)[0]}%/branch {cov(c2)[1]}%; reports v1 &amp; v2 (Excel, HTML, CSV, XML, biểu đồ); 4 defect; 11 mutant; Phần 3 và 4'],['Làm thêm','Test Part 3 chạy thật, impact analysis tự động (3.5), demo thứ tự (3.4), so sánh v1–v2'],['Còn thiếu','Chạy lại notebook trên Colab và chụp output; E12: chụp trang repo sau khi push; điền lý do nộp trễ vào email'],['Lưu ý','Đề nhắc "dùng nguyên test_report.py" và notebook khung nhưng chúng không có trong tài liệu đính kèm, nên <code>test_report.py</code> được viết lại theo đúng đặc tả (read_results, pass rate, req_covered, traceability)'],['E12 — GitHub',f'<a href="{GH}">{GH}</a>']],'info')}
</body></html>'''
(ROOT / 'report_src' / 'report.html').write_text(doc, encoding='utf-8')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.goto('file://' + str(ROOT / 'report_src' / 'report.html'))
    pg.pdf(path=str(ROOT / '21110418_NguyenViTri_STLab03.pdf'), format='A4', print_background=True, margin={'top': '16mm', 'bottom': '16mm', 'left': '14mm', 'right': '14mm'}, display_header_footer=True, header_template='<span></span>',
           footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#666">STLab03 – EduParking · <span class="pageNumber"></span>/<span class="totalPages"></span></div>')
    b.close()
print('ok', nfun, npar, funcs)
