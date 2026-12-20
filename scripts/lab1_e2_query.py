"""LAB 1 - E2: truy vấn tự thiết kế trên Bike Sharing.

Câu hỏi: nhu cầu thuê trung bình theo giờ (cnt) vào ngày làm việc so với ngày nghỉ,
chỉ xét giờ có thời tiết tốt (weathersit = 1).
  filter  : weathersit == 1
  groupBy : workingday, hr
  agg     : count, avg(cnt), max(cnt)
  orderBy : workingday, hr

Kiểm chứng độc lập: tính lại vài ô bằng module csv của Python (không dùng Spark/pandas).
"""
import csv
import json
from common import ROOT, spark_session
from pyspark.sql import functions as F

CSV = ROOT / "data/raw/hour.csv"
OUT = ROOT / "reports" / "lab1"


def check_python(workingday: int, hr: int):
    """Tính avg(cnt) và count bằng Python thuần cho một ô (workingday, hr), weathersit=1."""
    vals = []
    with CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["weathersit"] == "1" and int(row["workingday"]) == workingday and int(row["hr"]) == hr:
                vals.append(int(row["cnt"]))
    return len(vals), sum(vals) / len(vals)


spark = spark_session("ADM-Lab1-E2-Query")
try:
    df = spark.read.csv(str(CSV), header=True, inferSchema=True)
    q = (df.filter(F.col("weathersit") == 1)
           .groupBy("workingday", "hr")
           .agg(F.count("*").alias("n_hours"),
                F.round(F.avg("cnt"), 2).alias("avg_cnt"),
                F.max("cnt").alias("max_cnt"))
           .orderBy("workingday", "hr"))
    q.explain()
    q.show(48, truncate=False)
    rows = [r.asDict() for r in q.collect()]

    checks = []
    for wd, hr in [(1, 8), (1, 17), (0, 14)]:
        n_py, avg_py = check_python(wd, hr)
        sp = next(r for r in rows if r["workingday"] == wd and r["hr"] == hr)
        ok = sp["n_hours"] == n_py and abs(sp["avg_cnt"] - round(avg_py, 2)) < 1e-9
        checks.append({"workingday": wd, "hr": hr, "spark_n": sp["n_hours"], "python_n": n_py,
                       "spark_avg": sp["avg_cnt"], "python_avg": round(avg_py, 2), "match": ok})
        print(f"Kiểm chứng workingday={wd}, hr={hr}: Spark n={sp['n_hours']} avg={sp['avg_cnt']} | "
              f"Python n={n_py} avg={avg_py:.2f} -> {'KHỚP' if ok else 'LỆCH'}")
    assert all(c["match"] for c in checks)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "e2_query.json").write_text(json.dumps({"rows": rows, "checks": checks}, indent=2,
                                                  ensure_ascii=False), encoding="utf-8")
    print("Đã ghi", OUT / "e2_query.json")
finally:
    spark.stop()
