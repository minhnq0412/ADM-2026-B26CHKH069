"""LAB 1 - E1: so sánh local[1] và local[2] trên cùng workload.

Cách dùng:
    python scripts/lab1_e1_parallel.py            # chạy cả hai cấu hình, ghi JSON
    python scripts/lab1_e1_parallel.py --worker local[1]   # (nội bộ) một cấu hình

Mỗi cấu hình chạy trong một tiến trình Python/JVM riêng vì master của SparkContext
không đổi được sau khi khởi tạo. Mọi cấu hình khác giữ y như scripts/common.py,
chỉ thay master.
"""
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTERS = ["local[1]", "local[2]"]
RUNS = 5          # số lần đo sau warm-up (đề yêu cầu >= 3)
N_ROWS = 20_000_000


def jvm_stats(pid: int):
    """Thời gian CPU tích lũy (giây) và RSS (MB) của tiến trình JVM, đọc qua ps (macOS/Linux)."""
    out = subprocess.run(["ps", "-o", "time=,rss=", "-p", str(pid)],
                         capture_output=True, text=True).stdout.split()
    t, rss_kb = out[0], int(out[1])
    parts = [float(p) for p in t.replace("-", ":").split(":")]
    secs = 0.0
    for p in parts:
        secs = secs * 60 + p
    return secs, rss_kb / 1024


def worker(master: str):
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    from pyspark.sql import SparkSession, functions as F

    t0 = time.perf_counter()
    spark = (SparkSession.builder.appName(f"ADM-Lab1-E1-{master}")
             .master(master)
             .config("spark.sql.shuffle.partitions", "4")
             .config("spark.default.parallelism", "2")
             .config("spark.driver.memory", "2g")
             .config("spark.sql.session.timeZone", "UTC")
             .config("spark.ui.enabled", "false")
             .getOrCreate())
    startup = time.perf_counter() - t0
    spark.sparkContext.setLogLevel("ERROR")
    jvm_pid = spark.sparkContext._gateway.proc.pid
    try:
        df = (spark.range(0, N_ROWS)
              .withColumn("x", F.sqrt(F.col("id")) * F.sin(F.col("id")))
              .withColumn("g", F.col("id") % 100))

        def job():
            return df.groupBy("g").agg(F.sum("x").alias("s"), F.avg("x").alias("a")).collect()

        job()  # warm-up: không tính thời gian
        cpu0, _ = jvm_stats(jvm_pid)
        times = []
        for _ in range(RUNS):
            t = time.perf_counter()
            rows = job()
            times.append(time.perf_counter() - t)
        cpu1, rss_mb = jvm_stats(jvm_pid)
        wall = sum(times)
        result = {
            "master": master,
            "default_parallelism": spark.sparkContext.defaultParallelism,
            "partitions": df.rdd.getNumPartitions(),
            "groups": len(rows),
            "startup_s": round(startup, 3),
            "runs_s": [round(x, 3) for x in times],
            "median_s": round(statistics.median(times), 3),
            "jvm_cpu_s": round(cpu1 - cpu0, 2),
            "cpu_util_pct": round(100 * (cpu1 - cpu0) / wall, 1),
            "jvm_rss_mb": round(rss_mb, 1),
        }
    finally:
        spark.stop()
    print(json.dumps(result))


def main():
    results = []
    for m in MASTERS:
        print(f"Chạy {m}", flush=True)
        out = subprocess.run([sys.executable, __file__, "--worker", m],
                             capture_output=True, text=True, check=True).stdout
        r = json.loads(out.strip().splitlines()[-1])
        print(json.dumps(r, ensure_ascii=False), flush=True)
        results.append(r)
    speedup = results[0]["median_s"] / results[1]["median_s"]
    report = {"workload": f"spark.range({N_ROWS:,}) -> sqrt*sin -> groupBy(id%100).agg(sum,avg).collect()",
              "runs_per_config": RUNS, "cpu_cores_machine": os.cpu_count(),
              "results": results, "speedup_local2_vs_local1": round(speedup, 2)}
    out_dir = ROOT / "reports" / "lab1"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "e1_parallel.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Speedup local[2]/local[1] = {speedup:.2f}x")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(sys.argv[2])
    else:
        main()
