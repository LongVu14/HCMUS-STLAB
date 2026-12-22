"""test_report.py - đọc kết quả pytest (junit.xml + coverage.json) và xuất Test Report theo khung mẫu của thầy:
reports/<v>/ : junit.xml, pytest_log.txt, coverage.json, pytest_report.html (do pytest sinh) +
               test_execution.csv, test_report.xlsx (Summary/Traceability/Execution/Failures), chart.png, dashboard.html.
Dùng:  python test_report.py reports/v1 "EduParking v1"
"""
import csv, datetime, html, json, re, sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

REQ_DESC = {
 "REQ-01": "Biển số đúng dạng NNL-NNNNN (2 số, 1 chữ hoa, gạch nối, 5 số)",
 "REQ-02": "Giờ gửi làm tròn LÊN theo giờ, tối thiểu 1 giờ; đúng 60 phút = 1 giờ; giờ ra trước giờ vào báo INVALID_TIME",
 "REQ-03": "MOTORBIKE: 5.000đ cho 4 giờ đầu, thêm 2.000đ/giờ, tối đa 30.000đ; số giờ < 1 báo INVALID_HOURS",
 "REQ-04": "CAR: 20.000đ cho 2 giờ đầu, thêm 10.000đ/giờ, tối đa 200.000đ; loại xe khác báo INVALID_VEHICLE (cả khi check-in)",
 "REQ-05": "Tỉ lệ lấp đầy = số xe / sức chứa × 100; sức chứa ≤ 0 báo INVALID_CAPACITY",
 "REQ-06": "Được vào khi: biển số hợp lệ, không trong danh sách đen, nợ DƯỚI 100.000đ; ngược lại check-in báo NOT_ALLOWED",
 "REQ-07": "Check-in thành công: ghi nhận xe, số xe trong bãi tăng 1",
 "REQ-08": "Bãi đầy báo LOT_FULL; dữ liệu không đổi",
 "REQ-09": "Xe đang ở trong bãi check-in lại báo ALREADY_INSIDE; số xe không đổi",
 "REQ-10": "Check-out: trả về phí, số xe giảm 1, xóa xe khỏi bãi, doanh thu CỘNG DỒN",
 "REQ-11": "Check-out xe không có trong bãi báo NOT_INSIDE",
 "REQ-12": "Mất vé: cộng phụ thu 50.000đ vào phí VÀ vào doanh thu",
}
TYPES = ("positive", "negative", "edge")


def read_results(junit_path):
    """FAIL = <failure> (assertion sai). BLOCKED = <error>/<skipped> (test không chạy tới assert, vd lỗi trong
    setup_method hoặc import). Test không có 'TestReqNN' trong tên lớp -> requirement 'UNMAPPED'."""
    rows = []
    for tc in ET.parse(junit_path).getroot().iter("testcase"):
        m = re.search(r"TestReq(\d{2})", tc.get("classname", ""))
        name = tc.get("name", "")
        status, msg = "PASS", ""
        for tag, st in (("failure", "FAIL"), ("error", "BLOCKED"), ("skipped", "BLOCKED")):
            el = tc.find(tag)
            if el is not None:
                status, msg = st, (el.get("message") or "").replace("\n", " ")[:200]; break
        rows.append({"test_id": f"TC-{len(rows) + 1:03d}", "requirement": f"REQ-{m.group(1)}" if m else "UNMAPPED",
                     "type": next((t for t in TYPES if name.startswith(f"test_{t}_")), "other"),
                     "test_name": name, "status": status, "time_s": float(tc.get("time", 0)), "message": msg})
    return rows


def coverage_of(path):
    t = json.load(open(path))["totals"]
    return (round(100 * t["covered_lines"] / t["num_statements"], 1),
            round(100 * t["covered_branches"] / t["num_branches"], 1) if t["num_branches"] else 100.0)


def build(out_dir, title):
    out = Path(out_dir); rows = read_results(out / "junit.xml"); line, branch = coverage_of(out / "coverage.json")
    c = Counter(r["status"] for r in rows)
    covered = {r["requirement"] for r in rows if r["requirement"] in REQ_DESC}
    summary = {"executed": len(rows), "pass": c["PASS"], "fail": c["FAIL"], "blocked": c["BLOCKED"],
               "pass_rate_%": round(100 * c["PASS"] / len(rows), 1), "req_covered": f"{len(covered)}/{len(REQ_DESC)}",
               "line_cov_%": line, "branch_cov_%": branch}
    trace = []
    for req, desc in REQ_DESC.items():
        cc = Counter(r["status"] for r in rows if r["requirement"] == req)
        res = "FAIL" if cc["FAIL"] else "BLOCKED" if cc["BLOCKED"] else "PASS" if cc["PASS"] else "NO TEST"
        trace.append({"requirement": req, "description": desc, "PASS": cc["PASS"], "FAIL": cc["FAIL"], "BLOCKED": cc["BLOCKED"], "result": res})
    cols = ["test_id", "requirement", "type", "test_name", "status", "time_s", "message"]
    with open(out / "test_execution.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    import openpyxl
    from openpyxl.styles import Font
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    def sheet(name, headers, data, widths):
        ws = wb.create_sheet(name); ws.append(headers)
        for d in data: ws.append([d[h] for h in headers])
        for cell in ws[1]: cell.font = Font(bold=True)
        for i, wdt in enumerate(widths): ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = wdt
        ws.freeze_panes = "A2"
    sheet("Summary", list(summary), [summary], [11, 7, 7, 10, 14, 14, 13, 15])
    sheet("Traceability", ["requirement", "description", "PASS", "FAIL", "BLOCKED", "result"], trace, [14, 60, 7, 7, 10, 9])
    sheet("Execution", cols, rows, [10, 14, 11, 60, 9, 9, 10])
    sheet("Failures", cols, [r for r in rows if r["status"] != "PASS"], [10, 14, 11, 60, 9, 9, 10])
    wb.save(out / "test_report.xlsx")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.4), gridspec_kw={"width_ratios": [2.2, 1]})
    reqs = list(REQ_DESC); p = [t["PASS"] for t in trace]; f = [t["FAIL"] + t["BLOCKED"] for t in trace]
    a1.bar(reqs, p, color="#16a34a", label="PASS"); a1.bar(reqs, f, bottom=p, color="#dc2626", label="FAIL/BLOCKED")
    a1.set_title(title); a1.set_ylabel("Test cases"); a1.legend(); a1.tick_params(axis="x", rotation=45)
    tc_ = Counter(r["type"] for r in rows); order = sorted(TYPES, key=lambda t: tc_[t]); bars = a2.barh(order, [tc_[t] for t in order], color="#2f74b5")
    a2.bar_label(bars, padding=3); a2.set_title("Test type"); a2.set_xlim(0, max(tc_.values()) * 1.15)
    fig.tight_layout(); fig.savefig(out / "chart.png", dpi=115); plt.close(fig)
    def tab(rs, hs, cls=False):
        return "<table><tr>" + "".join(f'<th class="{h}">{h}</th>' for h in hs) + "</tr>" + "".join(
            "<tr>" + "".join(f'<td class="{r[h]}">{html.escape(str(r[h]))}</td>' if cls else f"<td>{html.escape(str(r[h]))}</td>" for h in hs) + "</tr>" for r in rs) + "</table>"
    cards = "".join(f'<div class="card"><b>{v}</b><span>{k}</span></div>' for k, v in summary.items())
    (out / "dashboard.html").write_text(f'''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
body{{font:14px Arial;margin:28px;color:#14233c}}h1{{color:#17385f;margin:0}}table{{border-collapse:collapse;width:100%;margin:8px 0 20px}}
td,th{{border:1px solid #cbd5e1;padding:6px 8px;text-align:left}}th{{background:#16385e;color:#fff}}
.card{{display:inline-block;background:#edf3f9;border-radius:10px;padding:10px 16px;margin:12px 8px 8px 0}}
.card b{{display:block;font-size:22px}}.PASS{{color:#15803d;font-weight:700}}.FAIL,.BLOCKED{{color:#b91c1c;font-weight:700}}
th.PASS,th.FAIL,th.BLOCKED{{color:#fff}}</style>
</head>
<body>
<h1>{html.escape(title)}</h1>
<div>Generated: {datetime.datetime.now().strftime("%d/%m/%Y %H:%M")}</div>
{cards}
<h2>Requirement traceability</h2>
{tab(trace, ["requirement", "description", "PASS", "FAIL", "BLOCKED", "result"], True)}<img src="chart.png" style="max-width:900px"><h2>Execution details</h2>{tab(rows, cols)}
</body>
</html>''', encoding="utf-8")
    print(f'[{title}] executed {summary["executed"]} | pass {summary["pass"]} | fail {summary["fail"]} | blocked {summary["blocked"]} | pass_rate {summary["pass_rate_%"]}% | req_covered {summary["req_covered"]} | line {line}% | branch {branch}%')
    return summary, rows


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else Path(sys.argv[1]).name)
