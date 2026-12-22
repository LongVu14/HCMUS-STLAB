"""Quy trình đúng như đề: v1 (parking_app chưa sửa) -> reports/v1 ; v2 (đã sửa) -> reports/v2 ; so sánh.  python run_all.py"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
import test_report as tr
ROOT = Path(__file__).resolve().parent
TESTS = ["test_functions.py", "test_parking.py"]


def pytest_in(cwd, version, extra=()):
    """Chạy pytest tại thư mục cwd (có parking_app.py + test) và ghi reports/<version> theo khung của thầy."""
    out = Path(cwd) / "reports" / version; out.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", *TESTS, "-q", "--tb=line", "-rf", "-p", "no:cacheprovider", f"--junitxml=reports/{version}/junit.xml",
           f"--html=reports/{version}/pytest_report.html", "--self-contained-html", "--cov=parking_app", "--cov-branch", f"--cov-report=json:reports/{version}/coverage.json", *extra]
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    log = (p.stdout + p.stderr).replace(str(Path(cwd)) + "/", "./").replace(str(Path(cwd)), ".")
    (out / "pytest_log.txt").write_text(log, encoding="utf-8")
    return p


def run_v1():
    work = Path(tempfile.mkdtemp(prefix="v1_"))
    shutil.copy(ROOT / "parking_app_v1.py", work / "parking_app.py")          # v1 đóng vai parking_app.py chưa sửa
    for f in TESTS + ["pytest.ini"]: shutil.copy(ROOT / f, work / f)
    pytest_in(work, "v1")
    dst = ROOT / "reports" / "v1"; shutil.rmtree(dst, ignore_errors=True); shutil.copytree(work / "reports" / "v1", dst)
    return tr.build(dst, "EduParking v1")


def run_v2():
    pytest_in(ROOT, "v2")
    return tr.build(ROOT / "reports" / "v2", "EduParking v2")


if __name__ == "__main__":
    s1, r1 = run_v1(); s2, r2 = run_v2()
    m1 = {r["test_name"] + r["requirement"]: r["status"] for r in r1}
    rows = [(a["test_id"], a["requirement"], a["test_name"], a["status"], b["status"]) for a, b in zip(r1, r2) if a["status"] != b["status"] or a["status"] != "PASS"]
    lines = ["| Chỉ số | v1 | v2 |", "|---|---|---|"] + [f"| {k} | {s1[k]} | {s2[k]} |" for k in s1]
    lines += ["", "| Test | REQ | Tên | v1 | v2 |", "|---|---|---|---|---|"] + [f"| {' | '.join(map(str, r))} |" for r in rows]
    (ROOT / "reports" / "compare_v1_v2.md").write_text("\n".join(lines), encoding="utf-8"); print("\n".join(lines))
