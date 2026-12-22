"""Bằng chứng chạy cho Part 3: 3.4 (phụ thuộc thứ tự), 3.5 (change impact), 3.8 (coverage 100% nhưng mutant sống)."""
import ast, json, os, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent; out = {}
def pytest_run(args, env=None, cwd=ROOT):
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args], cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True)
    return p.returncode, p.stdout

# 3.4 thứ tự chạy
B = "tests_demo/test_shared_bad.py"; F = "tests_demo/test_shared_fixed.py"
def order(f, a, b): return pytest_run([f"{f}::TestLot::{a}", f"{f}::TestLot::{b}"])[1].strip().splitlines()[-1]
out["3.4"] = {"bad_order_A_B": order(B, "test_positive_check_in", "test_positive_lot_starts_empty"),
              "bad_order_B_A": order(B, "test_positive_lot_starts_empty", "test_positive_check_in"),
              "fixed_order_A_B": order(F, "test_positive_check_in", "test_positive_lot_starts_empty"),
              "fixed_order_B_A": order(F, "test_positive_lot_starts_empty", "test_positive_check_in")}

# 3.5 change impact: CAR 25.000 / 2 giờ đầu, trần 250.000
import shutil, tempfile
def variant_dir(text, extra=()):
    w = Path(tempfile.mkdtemp(prefix="demo_")); (w / "parking_app.py").write_text(text, encoding="utf-8")
    for f in ("test_functions.py", "test_parking.py", *extra): shutil.copy(ROOT / f, w / f)
    return w
src = (ROOT / "parking_app.py").read_text(encoding="utf-8"); new = src.replace('"CAR": (20_000, 2, 10_000, 200_000)', '"CAR": (25_000, 2, 10_000, 250_000)'); assert new != src
w25 = variant_dir(new)
rc, o = pytest_run(["test_functions.py", "test_parking.py"], cwd=w25)
imp = sorted({l.split(" - ")[0].replace("FAILED ", "") for l in o.splitlines() if l.startswith("FAILED ")})
out["3.5"] = {"impacted_tests": imp, "summary": o.strip().splitlines()[-1],
              "new_edges": {"23h": 25_000 + 21 * 10_000, "24h": 25_000 + 22 * 10_000, "25h": min(25_000 + 23 * 10_000, 250_000)}}

# 3.8 coverage 100% (dòng của parking_fee) nhưng mutant bỏ trần vẫn sống
weak = ROOT / "tests_demo" / "test_weak_fee.py"
weak.write_text('import parking_app as app\n'
                'def test_positive_fee_small():\n    assert app.parking_fee("MOTORBIKE", 5) == 7_000\n'
                'def test_negative_vehicle():\n    try:\n        app.parking_fee("X", 1)\n    except ValueError:\n        pass\n'
                'def test_negative_hours():\n    try:\n        app.parking_fee("CAR", 0)\n    except ValueError:\n        pass\n', encoding="utf-8")
cov = ROOT / "mutants" / ".cov_weak"
subprocess.run([sys.executable, "-m", "coverage", "run", "--branch", f"--data-file={cov}", "--include=parking_app.py", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(weak)], cwd=ROOT, capture_output=True)
subprocess.run([sys.executable, "-m", "coverage", "json", f"--data-file={cov}", "-o", str(ROOT / "mutants" / "weak_cov.json")], cwd=ROOT, capture_output=True)
cj = json.load(open(ROOT / "mutants" / "weak_cov.json"))["files"]["parking_app.py"]
tree = ast.parse(src); fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "parking_fee")
body = {n.lineno for n in ast.walk(fn) if isinstance(n, ast.stmt) and n is not fn and not isinstance(n, ast.FunctionDef)}
exec_lines = set(cj["executed_lines"]); out["3.8"] = {"parking_fee_line_coverage_%": round(100 * len(body & exec_lines) / len(body))}
wm1 = variant_dir(src.replace("return min(fee, cap)", "return fee"), extra=())
shutil.copy(weak, wm1 / "test_weak_fee.py")
out["3.8"]["weak_suite_vs_M1"] = "survived" if pytest_run(["test_weak_fee.py"], cwd=wm1)[0] == 0 else "killed"
out["3.8"]["strong_suite_vs_M1"] = "killed" if pytest_run(["test_functions.py", "test_parking.py", "-x"], cwd=wm1)[0] != 0 else "survived"
(ROOT / "reports" / "part3_demos.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(out, indent=1, ensure_ascii=False))
