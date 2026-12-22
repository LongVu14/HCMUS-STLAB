"""Mutation testing thủ công trên v2: sinh từng mutant, chạy bộ test, ghi killed/survived. Dùng: python mutants.py"""
import json, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SRC = (ROOT / "parking_app.py").read_text(encoding="utf-8")
# id, mô tả, (old, new), ghi chú
MUTANTS = [
 ("M1", "Bỏ mức trần: return min(fee, cap) -> return fee", ("return min(fee, cap)", "return fee")),
 ("M2", "Nợ đúng 100.000 được vào: < -> <=", ("self.debts.get(plate, 0) < DEBT_LIMIT", "self.debts.get(plate, 0) <= DEBT_LIMIT")),
 ("M3", "Làm tròn giờ sai (60 phút thành 2 giờ)", ("max(1, math.ceil(seconds / 3600))", "int(seconds // 3600) + 1")),
 ("M4", "Phụ thu mất vé không vào doanh thu", ("        if lost_ticket:\n            fee += LOST_TICKET\n        self.revenue += fee", "        self.revenue += fee\n        if lost_ticket:\n            fee += LOST_TICKET")),
 ("M5", "Tăng occupied trước khi kiểm tra ALREADY_INSIDE", ('        if plate in self.inside:\n            raise ValueError("ALREADY_INSIDE")\n        self.occupied += 1', '        self.occupied += 1\n        if plate in self.inside:\n            raise ValueError("ALREADY_INSIDE")')),
 ("M6", "Gói đầu xe máy 4 giờ -> 3 giờ", ("(5_000, 4, 2_000, 30_000)", "(5_000, 3, 2_000, 30_000)")),
 ("M7", "Cho phép hours = 0: hours < 1 -> hours < 0", ("if hours < 1:", "if hours < 0:")),
 ("M8", "Bãi đầy dùng == thay >=", ("self.occupied >= self.capacity", "self.occupied == self.capacity")),
 ("M9", "Tối thiểu 0 giờ thay vì 1 giờ", ("max(1, math.ceil", "max(0, math.ceil")),
 ("M10", "occupancy_rate nhân 10 thay vì 100", ("occupied / capacity * 100", "occupied / capacity * 10")),
 ("M11", "Trần CAR 200.000 -> 250.000", ("200_000)}", "250_000)}")),
]
if __name__ == "__main__":
    import shutil, tempfile
    res = []; (ROOT / "mutants").mkdir(exist_ok=True)
    for mid, desc, (old, new) in MUTANTS:
        assert SRC.count(old) == 1, f"{mid}: mẫu thay thế không duy nhất ({SRC.count(old)})"
        work = Path(tempfile.mkdtemp(prefix=f"mut_{mid}_"))   # mutant đóng vai parking_app.py trong thư mục tạm
        (work / "parking_app.py").write_text(SRC.replace(old, new), encoding="utf-8")
        for f in ("test_functions.py", "test_parking.py"): shutil.copy(ROOT / f, work / f)
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "test_functions.py", "test_parking.py", "-p", "no:cacheprovider"], cwd=work, capture_output=True, text=True)
        killer = next((l.split("FAILED ")[1].split(" - ")[0] for l in p.stdout.splitlines() if l.startswith("FAILED ")), "")
        res.append({"id": mid, "mutant": desc, "status": "killed" if p.returncode != 0 else "survived", "killed_by": killer})
    (ROOT / "mutants" / "result.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    k = sum(r["status"] == "killed" for r in res); print(f"mutation score = {k}/{len(res)} = {100 * k / len(res):.0f}%")
    for r in res: print(f'  {r["id"]:4} {r["status"]:9} {r["mutant"]}  <- {r["killed_by"]}')
