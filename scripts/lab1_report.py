"""Sinh báo cáo Lab 1 (HTML rồi PDF qua Chrome headless) từ các JSON, log và ảnh trong reports/lab1."""
import csv
import html
import json
import re
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports" / "lab1"
MAHV = "B26CHKH069"
STUDENT = "Nguyen Quang Minh"
REPO_NAME = f"ADM-2026-{MAHV}"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT_HTML = LAB / f"ADM_{MAHV}_Lab01.html"
OUT_PDF = LAB / f"ADM_{MAHV}_Lab01.pdf"


def load(name):
    return json.loads((LAB / name).read_text(encoding="utf-8"))


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def vn(x, nd=2):
    """Định dạng số kiểu Việt Nam: dấu phẩy thập phân, dấu chấm hàng nghìn."""
    s = f"{x:,.{nd}f}" if isinstance(x, float) else f"{x:,}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def excerpt(rel, start_pat, n):
    """Trích n dòng của tệp, bắt đầu từ dòng đầu tiên khớp start_pat; trả về (dòng bắt đầu, HTML)."""
    lines = (ROOT / rel).read_text(encoding="utf-8").splitlines()
    i = next(k for k, ln in enumerate(lines) if re.search(start_pat, ln))
    body = "\n".join(f"{i + 1 + k:>3}  {html.escape(ln)}" for k, ln in enumerate(lines[i:i + n]))
    return i + 1, i + n, f"<pre class='code'>{body}</pre>"


def data_checks():
    rows = list(csv.DictReader((ROOT / "data/raw/hour.csv").open(encoding="utf-8")))
    cnt = [int(r["cnt"]) for r in rows]
    return {
        "n": len(rows),
        "identity_bad": sum(int(r["casual"]) + int(r["registered"]) != int(r["cnt"]) for r in rows),
        "hum0": sum(float(r["hum"]) == 0 for r in rows),
        "hum1": sum(float(r["hum"]) == 1 for r in rows),
        "wind0": sum(float(r["windspeed"]) == 0 for r in rows),
        "cnt_median": statistics.median(cnt),
        "days": len({r["dteday"] for r in rows}),
    }


def describe_table():
    """Đọc bảng describe() từ log thật của lab1_explore.py."""
    text = (LAB / "logs" / "explore.log").read_text(encoding="utf-8")
    block = text[text.index("|summary|"):].splitlines()
    out = []
    for ln in block:
        if ln.startswith("|"):
            out.append([c.strip() for c in ln.strip("|").split("|")])
    return out


def crop_terminal(src: Path, dst: Path, margin=40, title_h=90):
    """Cắt phần nền trống phía dưới và bên phải của ảnh Terminal; ảnh gốc trong evidence/ giữ nguyên."""
    import matplotlib.image as mpimg
    a = mpimg.imread(src)
    body = a[title_h:-12, 12:-12, :3].max(axis=2) > 0.35
    last_row = title_h + int(body.any(axis=1).nonzero()[0].max())
    last_col = 12 + int(body.any(axis=0).nonzero()[0].max())
    width = min(a.shape[1], max(last_col + margin, 1100))
    dst.parent.mkdir(parents=True, exist_ok=True)
    mpimg.imsave(dst, a[: min(a.shape[0], last_row + margin), :width])
    return width


def shot(name, num, title, note):
    p = LAB / "evidence" / f"{name}.png"
    width = 100
    if p.exists():
        width = crop_terminal(p, LAB / "figures" / "evidence" / f"{name}.png")
    # 1.600 px ảnh ứng với toàn bộ bề ngang trang, để chữ trong mọi ảnh có cùng cỡ
    img = (f"<img src='figures/evidence/{name}.png' style='width:{min(100, width / 16):.0f}%'>" if p.exists()
           else f"<div class='missing'>Chưa có ảnh evidence/{name}.png</div>")
    return (f"<figure>{img}<figcaption><b>Hình {num}.</b> {title}</figcaption>"
            f"<p class='note'>{note}</p></figure>")


def build():
    env = load("lab1_environment.json")
    env10 = load("lab1_environment_10groups.json")
    mach = load("machine.json")
    e1 = load("e1_parallel.json")
    e2 = load("e2_query.json")
    dc = data_checks()
    desc = describe_table()
    r1, r2 = e1["results"]
    sp = e1["speedup_local2_vs_local1"]

    code_commit = git("log", "-1", "--format=%H", "--", "scripts")
    remote = git("remote", "get-url", "origin") or f"https://github.com/<username>/{REPO_NAME}"
    remote = html.escape(remote.removesuffix(".git"))

    s_a, s_b, smoke_code = excerpt("scripts/lab1_smoke.py", r"spark_session\('ADM-Lab1-Smoke'\)", 4)
    c_a, c_b, common_code = excerpt("scripts/common.py", r"return \(SparkSession\.builder", 7)
    x_a, x_b, explore_code = excerpt("scripts/lab1_explore.py", r"df = spark\.read\.csv", 7)

    rows_by = {(r["workingday"], r["hr"]): r for r in e2["rows"]}
    wd_peak = max((r for r in e2["rows"] if r["workingday"] == 1), key=lambda r: r["avg_cnt"])
    we_peak = max((r for r in e2["rows"] if r["workingday"] == 0), key=lambda r: r["avg_cnt"])

    def cell(c):
        try:
            return vn(round(float(c), 4), 4).rstrip("0").rstrip(",") if "." in c else vn(int(c))
        except ValueError:
            return c

    desc_html = "".join(
        "<tr>" + "".join(f"<th>{c}</th>" if i == 0 or r == 0 else f"<td>{cell(c)}</td>"
                         for i, c in enumerate(row)) + "</tr>"
        for r, row in enumerate(desc))
    groups5 = ", ".join(f"{g}: {vn(c)}" for g, c in env["groups"])
    groups10 = ", ".join(f"{g}: {vn(c)}" for g, c in env10["groups"])
    checks_html = "".join(
        f"<tr><td>{c['workingday']}</td><td>{c['hr']}</td><td>{c['spark_n']}</td><td>{c['python_n']}</td>"
        f"<td>{vn(c['spark_avg'])}</td><td>{vn(c['python_avg'])}</td><td>{'Khớp' if c['match'] else 'Lệch'}</td></tr>"
        for c in e2["checks"])
    e2_rows_html = "".join(
        f"<tr><td>{h}</td><td>{vn(rows_by[(1, h)]['avg_cnt'])}</td><td>{vn(rows_by[(0, h)]['avg_cnt'])}</td></tr>"
        for h in (0, 7, 8, 9, 12, 14, 17, 18, 21))

    dictionary = [
        ("instant", "Số nguyên, ID", "Mã bản ghi", "Không dùng (định danh)"),
        ("dteday", "Ngày", "Ngày quan sát", "Dùng để tách train/test theo thời gian"),
        ("season", "Phân loại", "Mùa (1 đến 4)", "Đặc trưng"),
        ("yr", "Nhị phân", "0: 2011; 1: 2012", "Đặc trưng (xu hướng tăng)"),
        ("mnth", "Số nguyên", "Tháng (1 đến 12)", "Đặc trưng"),
        ("hr", "Số nguyên", "Giờ (0 đến 23)", "Đặc trưng mạnh nhất"),
        ("holiday", "Nhị phân", "Ngày lễ: 0/1", "Đặc trưng"),
        ("weekday", "Phân loại", "Ngày trong tuần (0 đến 6)", "Đặc trưng"),
        ("workingday", "Nhị phân", "Ngày làm việc: 0/1", "Đặc trưng mạnh"),
        ("weathersit", "Phân loại", "Mức thời tiết", "Đặc trưng nếu có dự báo thời tiết"),
        ("temp", "Số thực", "Nhiệt độ chuẩn hóa", "Đặc trưng nếu có dự báo"),
        ("atemp", "Số thực", "Nhiệt độ cảm nhận chuẩn hóa", "Gần trùng temp, cân nhắc bỏ một"),
        ("hum", "Số thực", "Độ ẩm chuẩn hóa", "Đặc trưng nếu có dự báo"),
        ("windspeed", "Số thực", "Tốc độ gió chuẩn hóa", "Đặc trưng nếu có dự báo"),
        ("casual", "Số nguyên", "Lượt thuê không đăng ký", "<b>Cấm dùng</b> (rò rỉ)"),
        ("registered", "Số nguyên", "Lượt thuê đăng ký", "<b>Cấm dùng</b> (rò rỉ)"),
        ("cnt", "Số nguyên, mục tiêu", "Tổng lượt thuê trong giờ", "Biến mục tiêu"),
    ]
    dict_html = "".join(f"<tr><td><code>{a}</code></td><td>{b}</td><td>{c}</td><td>{d}</td></tr>"
                        for a, b, c, d in dictionary)

    page = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><title>ADM_{MAHV}_Lab01</title>
<style>
@page {{ size: A4; margin: 18mm 16mm 18mm 16mm; }}
body {{ font-family: "Times New Roman", serif; font-size: 12pt; line-height: 1.4; color: #191919; }}
h1 {{ font-size: 17pt; margin: 0 0 4pt; }}
h2 {{ font-size: 14pt; margin: 16pt 0 6pt; border-bottom: 1px solid #c2c2c2; padding-bottom: 2pt; }}
h3 {{ font-size: 12.5pt; margin: 10pt 0 4pt; }}
p {{ margin: 4pt 0; text-align: justify; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 10.5pt; page-break-inside: avoid; }}
th, td {{ border: 1px solid #c2c2c2; padding: 3pt 5pt; text-align: left; vertical-align: top; }}
td code {{ word-break: break-all; }}
th {{ background: #f3f3f3; }}
caption {{ caption-side: top; text-align: left; font-weight: bold; padding-bottom: 3pt; }}
code {{ font-family: Menlo, monospace; font-size: 9.5pt; }}
pre.code {{ font-family: Menlo, monospace; font-size: 8.8pt; background: #f6f8fa; border: 1px solid #e1e4e8;
           padding: 6pt; white-space: pre-wrap; page-break-inside: avoid; }}
figure {{ margin: 8pt 0; page-break-inside: avoid; }}
figure img {{ max-width: 100%; max-height: 165mm; display: block; margin: 0 auto; border: 1px solid #ddd; }}
figcaption {{ font-size: 10.5pt; margin-top: 3pt; text-align: center; }}
.note {{ font-size: 10.5pt; color: #444; text-align: justify; }}
.missing {{ border: 2px dashed #ec4647; color: #ec4647; padding: 30pt; text-align: center; }}
.meta td {{ border: none; padding: 1pt 6pt 1pt 0; }}
.pb {{ page-break-before: always; }}
</style></head><body>

<p style="font-style:italic;color:#666">Học phần thạc sĩ: Khai phá dữ liệu nâng cao</p>
<h1>Lab 01. Thiết lập Spark local và khảo sát dữ liệu Bike Sharing</h1>

<h2>1. Thông tin học viên và mục tiêu</h2>
<table class="meta">
<tr><td>Học viên</td><td>{STUDENT}</td></tr>
<tr><td>Mã học viên</td><td>{MAHV}</td></tr>
<tr><td>Kho GitHub</td><td>{remote}</td></tr>
<tr><td>Tag / commit mã</td><td><code>lab01</code> / <code>{code_commit}</code></td></tr>
</table>
<p>Mục tiêu: cài Python 3.11, JDK 17 và PySpark 3.5.10 trên máy cá nhân; chạy được Spark DataFrame ở chế độ
<code>local[2]</code>, đọc output và số phân vùng; ghi nhật ký cấu hình và sự cố; nhận diện bài toán Bike Sharing,
17 thuộc tính, biến mục tiêu và nguy cơ rò rỉ dữ liệu. Đề hướng dẫn trên Windows PowerShell; bài này thực hiện trên
<b>macOS</b>, mọi lệnh đã chuyển sang cú pháp Unix (<code>.venv/bin/python</code>, dấu <code>/</code>).</p>

<h2>2. Môi trường, đầu vào và nguồn dữ liệu</h2>
<table><caption>Bảng 1. Cấu hình máy và phiên bản phần mềm</caption>
<tr><th>Thành phần</th><th>Giá trị</th></tr>
<tr><td>Hệ điều hành</td><td>{mach['os']}, kernel {mach['kernel']}, kiến trúc {mach['arch']}</td></tr>
<tr><td>CPU / RAM</td><td>{mach['cpu']}, {mach['cpu_cores']} nhân / {mach['ram_gb']} GB</td></tr>
<tr><td>Python (venv)</td><td>{mach['python']}</td></tr>
<tr><td>Java / JAVA_HOME</td><td>OpenJDK {mach['java']} / <code>{mach['java_home']}</code></td></tr>
<tr><td>PySpark / master</td><td>{mach['pyspark']} / <code>{env['master']}</code></td></tr>
<tr><td>Thời gian tạo venv và cài requirements</td><td>{mach['install_venv_requirements_seconds']} giây (đo bằng <code>date +%s</code>)</td></tr>
</table>
<p>Máy vượt yêu cầu tối thiểu của đề (RAM 8 GB, CPU 2 nhân). Đề ghi máy Windows/Linux x64; máy này là macOS
arm64. PySpark là gói Python thuần chạy trên JVM, nên không phụ thuộc kiến trúc CPU, và macOS không gặp lỗi
<code>winutils</code> như Windows.</p>

<p><b>Bài toán.</b> Dự báo tổng lượt thuê xe đạp trong một giờ (<code>cnt</code>) từ thông tin lịch và thời tiết.
Chuỗi bốn Lab đi từ thu thập, lưu trữ Bronze/Silver đến huấn luyện mô hình.
<b>Nguồn dữ liệu:</b> chọn phương án A, tệp mô phỏng <code>data/raw/hour.csv</code> có sẵn trong Starter
(seed 2026, {vn(dc['n'])} dòng, {dc['days']} ngày, năm 2011 đến 2012). Dữ liệu này không phải quan sát thật, nên
không suy rộng kết quả thành kết luận về hành vi người dùng. Schema theo UCI Bike Sharing
(Fanaee-T, 2013, DOI 10.24432/C5W894, CC BY 4.0). Nguồn được ghi trong <code>data/PROVENANCE.md</code>.</p>

<table><caption>Bảng 2. Từ điển 17 thuộc tính và vai trò dự kiến trong mô hình</caption>
<tr><th>Thuộc tính</th><th>Loại / vai trò</th><th>Ý nghĩa</th><th>Dùng khi mô hình hóa</th></tr>
{dict_html}
</table>

<h2>3. Quy trình và mã trọng tâm</h2>
<table><caption>Bảng 3. Lệnh trong đề (Windows) và lệnh tương đương đã chạy trên macOS</caption>
<tr><th>Bước</th><th>Windows PowerShell (đề)</th><th>macOS (đã chạy)</th></tr>
<tr><td>Kiểm tra</td><td><code>py -3.11 --version; java -version; $env:JAVA_HOME; where.exe java</code></td>
<td><code>python3.11 --version; java -version; echo $JAVA_HOME; which java</code></td></tr>
<tr><td>Cài JDK</td><td>Temurin 17, đặt JAVA_HOME trong Environment Variables</td>
<td><code>brew install openjdk@17</code>; <code>export JAVA_HOME=/opt/homebrew/opt/openjdk@17/...</code></td></tr>
<tr><td>Venv</td><td><code>py -3.11 -m venv .venv</code></td><td><code>python3.11 -m venv .venv</code></td></tr>
<tr><td>Cài gói</td><td><code>.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt</code></td>
<td><code>.venv/bin/python -m pip install -r requirements.txt</code></td></tr>
<tr><td>Smoke</td><td><code>... scripts\\lab1_smoke.py; Get-Content ...json</code></td>
<td><code>.venv/bin/python scripts/lab1_smoke.py; cat reports/lab1_environment.json</code></td></tr>
<tr><td>Xem CSV</td><td><code>Get-Item ...; Get-Content ... -TotalCount 6</code></td>
<td><code>ls -la data/raw/hour.csv; head -n 6 data/raw/hour.csv</code></td></tr>
</table>
<p>Toàn bộ chuỗi lệnh được đóng gói trong <code>scripts/lab1_demo_macos.sh</code>, chạy lần lượt từng bước và dừng
để chụp ảnh minh chứng.</p>

<h3>3.1. Cấu hình Spark chung: <code>scripts/common.py</code>, dòng {c_a} đến {c_b}</h3>
{common_code}
<p><code>SparkSession.builder ... getOrCreate()</code> tạo điểm vào duy nhất của Spark SQL. <code>.master('local[2]')</code>
chạy driver và executor trong cùng một JVM với 2 luồng thực thi. <code>spark.default.parallelism = 2</code> khiến
<code>spark.range</code> chia dữ liệu thành 2 phân vùng; <code>spark.sql.shuffle.partitions = 4</code> giảm số phân
vùng sau shuffle từ mặc định 200 xuống 4, hợp với dữ liệu nhỏ.</p>

<h3>3.2. Smoke test: <code>scripts/lab1_smoke.py</code>, dòng {s_a} đến {s_b}</h3>
{smoke_code}
<p><code>spark.range(0, 10000)</code> tạo DataFrame một cột <code>id</code>. <code>withColumn('group_id', id % 5)</code>
thêm cột nhóm. <code>groupBy('group_id').count()</code> là phép gộp, cần shuffle. Ba phép trên đều là
<b>transformation</b>: Spark chỉ ghi lại kế hoạch logic, chưa đọc hay tính dữ liệu nào. <code>collect()</code> và
<code>df.count()</code> là <b>action</b>: chúng cần trả một giá trị cụ thể về driver (danh sách hàng, một con số),
nên buộc Spark tối ưu kế hoạch, chia stage, giao task cho executor và thực thi thật. <code>spark.stop()</code> trong
khối <code>finally</code> giải phóng JVM kể cả khi <code>assert</code> thất bại.</p>

<h3>3.3. Khảo sát dữ liệu: <code>scripts/lab1_explore.py</code>, dòng {x_a} đến {x_b}</h3>
{explore_code}
<p><code>inferSchema=True</code> khiến Spark đọc trước toàn bộ tệp để đoán kiểu, nên riêng lệnh đọc đã sinh một job.
Đề lưu ý cách này chỉ dùng để khảo sát; Lab 2 sẽ khai báo schema tường minh.</p>

<h2>4. Kết quả</h2>
<h3>4.1. Môi trường và smoke test</h3>
{shot("01_versions", 1, "Kiểm tra phiên bản Java, Python, PySpark và JAVA_HOME trên macOS",
      "java -version báo 17.x và JAVA_HOME trỏ tới thư mục JDK 17 của Homebrew, đúng tiêu chí Bước 1. Máy còn cài JDK 21 làm mặc định, nên JAVA_HOME phải đặt tường minh (xem Mục 5).")}
{shot("02_project_venv", 2, "Thư mục dự án và môi trường ảo .venv",
      ".venv nằm trong thư mục dự án nhưng bị loại khỏi Git bởi .gitignore, đúng yêu cầu không nộp venv.")}
{shot("03_smoke_5groups", 3, "Chạy lab1_smoke.py với mã mặc định",
      f"Kết quả đúng kỳ vọng: master {env['master']}, {vn(env['rows'])} dòng, {env['partitions']} phân vùng, 5 nhóm mỗi nhóm 2.000 bản ghi. Cảnh báo NativeCodeLoader là thông tin, không phải lỗi.")}
<table><caption>Bảng 4. Nội dung reports/lab1_environment.json (mã mặc định)</caption>
<tr><th>spark_version</th><th>python</th><th>master</th><th>rows</th><th>partitions</th><th>groups (group_id: count)</th></tr>
<tr><td>{env['spark_version']}</td><td>{env['python']}</td><td>{env['master']}</td><td>{vn(env['rows'])}</td><td>{env['partitions']}</td><td>{groups5}</td></tr>
</table>

<h3>4.2. Khảo sát Bike Sharing</h3>
{shot("06_input_file", 4, "Kiểm tra tệp đầu vào data/raw/hour.csv",
      f"Tệp có {vn(dc['n'] + 1)} dòng kể cả header, tức {vn(dc['n'])} dòng dữ liệu, khớp số dòng kỳ vọng của phương án A.")}
{shot("07_explore_schema", 5, "lab1_explore.py: printSchema()",
      "inferSchema nhận đúng 17 cột: dteday kiểu date, bốn biến thời tiết kiểu double, các cột còn lại kiểu integer.")}
{shot("08_explore_stats", 6, "lab1_explore.py: 10 dòng mẫu, số dòng/cột và describe()",
      f"Number of rows {vn(dc['n'])}, Number of columns 17, đúng với bảng đối chiếu ở Bước 6.4 cho dữ liệu synthetic.")}
<table><caption>Bảng 5. Thống kê mô tả 4 thuộc tính (temp, hum, windspeed đã chuẩn hóa về [0, 1], không đơn vị; cnt tính bằng lượt/giờ)</caption>
{desc_html}
</table>
<p><b>Nhận xét.</b> Không có giá trị thiếu: cả bốn cột đều có count = {vn(dc['n'])}. <code>temp</code> có trung bình
gần 0,50 và trải gần hết khoảng [0, 1], phù hợp chu kỳ mùa trong năm. <code>hum</code> chạm cả hai biên:
{dc['hum0']} giờ có độ ẩm 0 và {dc['hum1']} giờ có độ ẩm 1, còn <code>windspeed</code> có {dc['wind0']} giờ bằng 0.
Đây là dấu vết của bước cắt giá trị về [0, 1] trong generator; độ ẩm 0 khó có thật, nên cần xem xét ở bước làm sạch
Lab 3. <code>cnt</code> có trung bình {vn(float(desc[2][4]))}, trung vị {dc['cnt_median']:g}, độ lệch chuẩn {vn(float(desc[3][4]))},
nằm trong [1, 388]. Phân phối này hẹp hơn nhiều so với dữ liệu UCI thật (tối đa 977), là khác biệt mong đợi giữa
dữ liệu mô phỏng và dữ liệu quan sát.</p>

<p><b>Biến mục tiêu và rò rỉ dữ liệu.</b> Biến mục tiêu là <code>cnt</code>. Kiểm tra bằng Python thuần trên toàn bộ
{vn(dc['n'])} dòng cho thấy <code>cnt = casual + registered</code> đúng ở mọi dòng (số dòng sai: {dc['identity_bad']}).
Vì vậy, nếu đưa <code>casual</code> và <code>registered</code> của chính giờ cần dự báo vào đầu vào, mô hình chỉ cần
cộng hai cột để ra đáp án, đạt sai số gần 0 trên tập kiểm tra nhưng vô dụng khi triển khai, vì lúc dự báo chưa ai biết
hai con số này. <code>instant</code> là mã định danh tăng dần, dùng làm đặc trưng sẽ cho mô hình học xu hướng theo thứ
tự dòng thay vì theo thời gian thật. Các biến thời tiết chỉ dùng được nếu có giá trị dự báo tại thời điểm dự báo.</p>

<h2>5. Thay đổi cá nhân, lỗi và cách xử lý</h2>
<h3>5.1. Thay đổi bắt buộc: 5 nhóm thành 10 nhóm</h3>
<p>Sửa ba chỗ trong <code>lab1_smoke.py</code>: <code>% 5</code> thành <code>% 10</code>, điều kiện
<code>len(groups) == 10</code> và <code>c == 1000</code>. Diff lưu tại <code>reports/lab1/change_5_to_10.diff</code>.
Sau khi chạy, mã được khôi phục bằng <code>git checkout</code> và chạy lại để JSON trở về trạng thái mặc định.</p>
<table><caption>Bảng 6. Kết quả trước và sau thay đổi</caption>
<tr><th>Chỉ tiêu</th><th>Mặc định (% 5)</th><th>Thay đổi (% 10)</th></tr>
<tr><td>rows</td><td>{vn(env['rows'])}</td><td>{vn(env10['rows'])}</td></tr>
<tr><td>partitions</td><td>{env['partitions']}</td><td>{env10['partitions']}</td></tr>
<tr><td>Số nhóm</td><td>{len(env['groups'])}</td><td>{len(env10['groups'])}</td></tr>
<tr><td>Bản ghi mỗi nhóm</td><td>{groups5}</td><td>{groups10}</td></tr>
<tr><td>assert</td><td>Đạt</td><td>Đạt</td></tr>
</table>
<p>Tổng số dòng và số phân vùng không đổi, vì phân vùng do <code>spark.default.parallelism</code> quyết định chứ
không do số nhóm. Chỉ kết quả gộp thay đổi: 10.000 chia đều cho 10 nhóm, mỗi nhóm 1.000.</p>
{shot("04_smoke_10groups", 7, "Smoke test sau khi đổi thành 10 nhóm", "Mười nhóm, mỗi nhóm 1.000 bản ghi; hai assert mới đều đạt.")}
{shot("05_smoke_restored", 8, "Khôi phục mã mặc định", "git diff trống sau khi khôi phục, xác nhận lab1_smoke.py trở lại nguyên trạng Starter.")}

<h3>5.2. Nhật ký sự cố</h3>
<table><caption>Bảng 7. Sự cố gặp phải trên macOS và cách xử lý</caption>
<tr><th>Hiện tượng</th><th>Nguyên nhân</th><th>Cách xử lý</th></tr>
<tr><td>java -version báo 21.0.8</td><td>Máy đã cài openjdk@21 qua Homebrew làm mặc định</td>
<td>Cài thêm <code>openjdk@17</code>, đặt <code>JAVA_HOME</code> và <code>PATH</code> trỏ JDK 17 cho phiên làm việc; không gỡ JDK 21</td></tr>
<tr><td><code>/usr/libexec/java_home -v 17</code> vẫn trả JDK 21, không báo lỗi</td>
<td>Homebrew không đăng ký JDK 17 vào <code>/Library/Java/JavaVirtualMachines</code></td>
<td>Dùng đường dẫn trực tiếp <code>/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home</code></td></tr>
<tr><td><code>python3</code> là 3.9.6</td><td>Python hệ thống của macOS</td>
<td>Tạo venv bằng <code>python3.11</code> của Homebrew, luôn gọi <code>.venv/bin/python</code></td></tr>
<tr><td>WARN NativeCodeLoader</td><td>Không có thư viện native Hadoop cho macOS arm64</td>
<td>Bỏ qua; Spark tự dùng lớp Java thay thế, kết quả không đổi</td></tr>
<tr><td>Ảnh chụp tự động chỉ ra hình nền</td><td>Tiến trình chụp chưa có quyền Screen Recording của macOS</td>
<td>Cấp quyền Screen Recording cho Terminal trong System Settings, rồi chạy <code>AUTO=1 bash scripts/lab1_demo_macos.sh</code> để tự chụp từng bước</td></tr>
</table>

<h2>6. Nhiệm vụ mở rộng</h2>
<h3>6.1. E1: so sánh local[1] và local[2]</h3>
<p>Workload: <code>{html.escape(e1['workload'])}</code>. Mỗi cấu hình chạy trong một tiến trình riêng, vì master của
SparkContext không đổi được sau khi tạo. Mọi cấu hình khác giữ như <code>common.py</code>, chỉ tắt Spark UI. Mỗi
cấu hình chạy một lần khởi động (warm-up, không tính) rồi đo {e1['runs_per_config']} lần, lấy median. CPU là thời gian
CPU của tiến trình JVM chia cho thời gian thực, đọc bằng <code>ps</code>; RAM là RSS của JVM.</p>
<table><caption>Bảng 8. Kết quả E1 (thời gian tính bằng giây)</caption>
<tr><th>master</th><th>Phân vùng</th><th>Khởi động</th><th>5 lần đo</th><th>Median</th><th>CPU JVM</th><th>RSS JVM</th></tr>
<tr><td>{r1['master']}</td><td>{r1['partitions']}</td><td>{vn(r1['startup_s'], 3)}</td><td>{', '.join(vn(x, 3) for x in r1['runs_s'])}</td><td>{vn(r1['median_s'], 3)}</td><td>{vn(r1['cpu_util_pct'], 0)}%</td><td>{vn(r1['jvm_rss_mb'], 0)} MB</td></tr>
<tr><td>{r2['master']}</td><td>{r2['partitions']}</td><td>{vn(r2['startup_s'], 3)}</td><td>{', '.join(vn(x, 3) for x in r2['runs_s'])}</td><td>{vn(r2['median_s'], 3)}</td><td>{vn(r2['cpu_util_pct'], 0)}%</td><td>{vn(r2['jvm_rss_mb'], 0)} MB</td></tr>
</table>
<figure><img src="figures/fig2_e1_parallel.png" style="max-height:70mm"><figcaption><b>Hình 9.</b> Median thời gian job theo cấu hình (giây)</figcaption></figure>
<p><code>local[2]</code> nhanh hơn {vn(sp)} lần, không đạt 2 lần. Qua năm lần chạy toàn bộ thí nghiệm, tỉ lệ này dao động
từ 1,72 đến 1,81. Có ba lý do. Thứ nhất, chỉ phần quét và tính trên 2 phân vùng được chia đôi; các phần cố
định như lập lịch task, shuffle 100 nhóm sang 4 phân vùng và <code>collect</code> về driver không nhanh lên theo số
luồng. Thứ hai, ngay cả <code>local[1]</code> cũng dùng khoảng {vn(r1['cpu_util_pct'], 0)}% CPU, vì JVM còn các
luồng nền như GC và JIT, nên mức nền đã vượt một nhân. Thứ ba, M1 Pro có cả nhân hiệu năng và nhân tiết kiệm điện,
hai luồng không chắc được xếp lên hai nhân giống nhau. Thời gian khởi động SparkSession khoảng 1,2 đến 1,8 giây, ngang
một lần chạy job; với dữ liệu nhỏ, phần overhead này lấn át lợi ích song song.</p>

<h3>6.2. E2: truy vấn tự thiết kế</h3>
<p>Truy vấn so sánh lượt thuê trung bình theo giờ giữa ngày làm việc và ngày nghỉ, chỉ xét các giờ thời tiết tốt
(<code>weathersit = 1</code>). Truy vấn trong <code>scripts/lab1_e2_query.py</code>:
<code>filter(weathersit == 1).groupBy(workingday, hr).agg(count, avg(cnt), max(cnt)).orderBy(workingday, hr)</code>.
Kế hoạch vật lý (<code>explain()</code>) cho thấy điều kiện lọc được đẩy xuống lúc đọc CSV (PushedFilters) và Spark
chỉ đọc 4 cột cần thiết.</p>
<figure><img src="figures/fig3_e2_hourly.png" style="max-height:72mm"><figcaption><b>Hình 10.</b> cnt trung bình theo giờ, ngày làm việc và ngày nghỉ, weathersit = 1 (lượt/giờ)</figcaption></figure>
<table><caption>Bảng 9. Trích kết quả (cnt trung bình, lượt/giờ)</caption>
<tr><th>hr</th><th>Ngày làm việc</th><th>Ngày nghỉ/lễ</th></tr>{e2_rows_html}</table>
<p>Ngày làm việc có hai đỉnh giờ đi làm, 7 đến 8 giờ và 17 đến 18 giờ, cao nhất {vn(wd_peak['avg_cnt'])} lượt lúc
{wd_peak['hr']} giờ. Ngày nghỉ có một vùng cao kéo dài từ 10 đến 17 giờ, cao nhất {vn(we_peak['avg_cnt'])} lượt lúc
{we_peak['hr']} giờ. Hai hình dạng này phản ánh đúng các quy tắc commute và leisure trong <code>generate_data.py</code>,
nên chúng xác nhận cách sinh dữ liệu chứ không phải phát hiện về người dùng thật. Ý nghĩa cho Lab 4: tương tác giữa
<code>hr</code> và <code>workingday</code> là thông tin quan trọng, mô hình tuyến tính đơn giản khó nắm được nếu không
tạo đặc trưng tương tác.</p>
<table><caption>Bảng 10. Kiểm chứng độc lập bằng module csv của Python (không dùng Spark, không dùng pandas)</caption>
<tr><th>workingday</th><th>hr</th><th>n (Spark)</th><th>n (Python)</th><th>avg (Spark)</th><th>avg (Python)</th><th>Kết quả</th></tr>
{checks_html}</table>
{shot("09_e1_parallel", 11, "Ảnh chạy E1", "Ảnh chụp lần chạy E1 sinh ra reports/lab1/e1_parallel.json dùng trong Bảng 8.")}
{shot("10_e2_query", 12, "Ảnh chạy E2 và kết quả kiểm chứng", "Cả ba ô kiểm chứng đều khớp giữa Spark và Python.")}

<h2>7. Bài tập ngắn</h2>
<p><b>Bài tập 1: local[2] và cluster.</b> <code>local[2]</code> chạy driver và executor trong <i>một</i> tiến trình JVM trên <i>một</i> máy, với 2
luồng xử lý task. Không có cluster manager (Standalone, YARN, Kubernetes), không có executor ở máy khác, shuffle không
đi qua mạng, và nếu máy hỏng thì toàn bộ job dừng. Số trong ngoặc chỉ là số luồng, nên đây là song song trên một máy,
không phải hệ phân tán.</p>
<p><b>Bài tập 2: sơ đồ pipeline.</b> Pipeline bốn Lab theo các bước KDD được thể hiện ở Hình 13.</p>
<figure><img src="figures/fig1_kdd_pipeline.png" style="max-height:50mm"><figcaption><b>Hình 13.</b> Pipeline input, Spark, Parquet, Silver, Machine Learning, Metrics và Lab tương ứng</figcaption></figure>
<p><b>Bài tập 3: lazy evaluation.</b> Lazy evaluation: transformation chỉ bổ sung vào kế hoạch logic (DAG), chưa thực thi. Khi gặp action,
Catalyst tối ưu cả kế hoạch, ví dụ đẩy filter xuống nguồn và chỉ đọc cột cần dùng như ở E2, rồi mới chạy. Trong
<code>lab1_smoke.py</code>: transformation là <code>withColumn</code>, <code>groupBy(...).count()</code>; action là
<code>collect()</code> và <code>df.count()</code>. Trong <code>lab1_explore.py</code>: action là <code>show()</code>
và <code>count()</code>. Riêng <code>describe()</code> là transformation, <code>.show()</code> sau nó mới kích hoạt tính toán.</p>
<p><b>Bài tập 4: phiên bản và thời gian cài đặt.</b> Java OpenJDK {mach['java']}, Python {mach['python']}, PySpark {mach['pyspark']}, RAM {mach['ram_gb']} GB,
{mach['os']}. Tạo venv và cài requirements mất {mach['install_venv_requirements_seconds']} giây; cài JDK 17 qua Homebrew
mất thêm vài phút (không đo). Python 3.11 đã có sẵn trên máy.</p>
<p><b>Bài tập 5: biến mục tiêu, đặc trưng và rò rỉ dữ liệu.</b> Biến mục tiêu: <code>cnt</code>. Đặc trưng tiềm năng: <code>hr</code>, <code>workingday</code>,
<code>weekday</code>, <code>season</code>, <code>mnth</code>, <code>yr</code>, <code>holiday</code>,
<code>weathersit</code>, <code>temp</code>, <code>hum</code>, <code>windspeed</code>. <code>casual</code> và
<code>registered</code> gây rò rỉ vì tổng của chúng đúng bằng <code>cnt</code> ở cả {vn(dc['n'])} dòng (Mục 4.2).</p>

<h2>8. Kết luận, tài liệu tham khảo, khai báo AI</h2>
<p>Môi trường Spark local chạy ổn định trên macOS với JDK 17 và Python 3.11. Smoke test cho đúng 5 nhóm x 2.000 bản ghi;
thay đổi sang 10 nhóm cho đúng 10 x 1.000. Tệp dữ liệu mô phỏng có {vn(dc['n'])} dòng, 17 cột, không thiếu giá trị.
Biến mục tiêu là <code>cnt</code>, và hai cột <code>casual</code>, <code>registered</code> phải loại khỏi đầu vào.
Hạn chế: dữ liệu là mô phỏng; số đo E1 chỉ trên một máy; <code>local[2]</code> không mô phỏng được chi phí mạng của cluster thật.</p>
<p><b>Tài liệu tham khảo.</b> [1] Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository,
DOI 10.24432/C5W894. [2] Apache Spark 3.5 Documentation, https://spark.apache.org/docs/3.5.10/.
[3] Fayyad, U., Piatetsky-Shapiro, G., Smyth, P. (1996). From Data Mining to Knowledge Discovery in Databases. AI Magazine 17(3).
[4] Tài liệu Lab 01 và gói ADM_Local_Spark_Starter của học phần.</p>
<p><b>Phân định mã nguồn.</b> Có sẵn trong Starter, không sửa: <code>common.py</code>, <code>lab1_smoke.py</code>,
<code>generate_data.py</code>, <code>requirements.txt</code>, <code>hour.csv</code>. Chép theo đề: <code>lab1_explore.py</code>.
Tự viết: <code>lab1_e1_parallel.py</code>, <code>lab1_e2_query.py</code>, <code>lab1_report.py</code>, README, PROVENANCE.
Có AI hỗ trợ: <code>lab1_figures.py</code> (vẽ hình), <code>lab1_demo_macos.sh</code> (script demo), phần chuyển lệnh Windows sang macOS.
Commit đầu tiên của kho là Starter nguyên trạng.</p>
<p><b>Khai báo AI.</b> Có sử dụng Claude Code để: chuyển lệnh Windows sang macOS, vẽ hình, script demo.</p>
<p><b>Nộp bài.</b> Repository: {remote}. Tag: <code>lab01</code>. Commit chứa mã và kết quả Lab 1:
<code>{code_commit}</code>. Tag <code>lab01</code> trỏ tới commit kế tiếp, có thêm báo cáo này; mã commit đầy đủ của tag
được ghi trên LMS (<code>git rev-parse lab01</code>).</p>
</body></html>"""
    OUT_HTML.write_text(page, encoding="utf-8")
    print("Đã ghi", OUT_HTML)
    missing = [p for p in re.findall(r"evidence/(\w+)\.png", page) if not (LAB / "evidence" / f"{p}.png").exists()]
    if missing:
        print("Thiếu ảnh:", ", ".join(sorted(set(missing))))
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri()],
                   check=True, capture_output=True)
    print("Đã ghi", OUT_PDF)


if __name__ == "__main__":
    build()
