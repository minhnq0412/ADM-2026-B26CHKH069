# ADM-2026-B26CHKH069

Kho mã thực hành học phần Khai phá dữ liệu nâng cao (thạc sĩ), dùng xuyên suốt bốn Lab. Bài toán: thu thập, lưu trữ, tiền xử lý và dự báo nhu cầu thuê xe đạp theo giờ bằng Apache Spark chạy local, không dùng cloud.

| Lab | Nội dung | Tag | Trạng thái |
|---|---|---|---|
| Lab 01 | Thiết lập Spark local, smoke test, khảo sát Bike Sharing | `lab01` | Hoàn thành |
| Lab 02 | Nạp CSV, Bronze Parquet, streaming | `lab02` | Chưa làm |
| Lab 03 | Làm sạch, tạo Silver | `lab03` | Chưa làm |
| Lab 04 | Huấn luyện, đánh giá ML/ANN | `lab04` | Chưa làm |

## Môi trường đã chạy

Đề bài viết cho Windows PowerShell. Kho này chạy trên **macOS**, lệnh đã được chuyển sang cú pháp Unix (`.venv/bin/python`, dấu `/`).

| Thành phần | Phiên bản |
|---|---|
| Hệ điều hành | macOS 15.5 (24F74), arm64 |
| Máy | Apple M1 Pro, 10 nhân, RAM 32 GB |
| Python | 3.11.15 (Homebrew) |
| Java | OpenJDK 17.0.21.1 (Homebrew `openjdk@17`) |
| PySpark | 3.5.10, master `local[2]` |

## Cài đặt trên macOS

```bash
brew install python@3.11 openjdk@17
# brew không đăng ký JDK 17 với /usr/libexec/java_home, nên đặt JAVA_HOME trực tiếp:
export JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
export PATH="$JAVA_HOME/bin:$PATH"
java -version                       # phải là 17.x

python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -r requirements-extra.txt   # matplotlib, chỉ để vẽ hình báo cáo
```

Trên Windows dùng lệnh trong `docs/STARTER_README.md` (README gốc của Starter).

## Chạy Lab 1

```bash
.venv/bin/python scripts/lab1_smoke.py        # 10.000 dòng, 5 nhóm x 2.000
cat reports/lab1_environment.json
head -n 6 data/raw/hour.csv
.venv/bin/python scripts/lab1_explore.py      # schema, 10 dòng, số dòng/cột, describe
.venv/bin/python scripts/lab1_e1_parallel.py  # E1: local[1] so với local[2]
.venv/bin/python scripts/lab1_e2_query.py     # E2: cnt trung bình theo giờ, có kiểm chứng
.venv/bin/python scripts/lab1_figures.py      # vẽ hình từ JSON
.venv/bin/python scripts/lab1_report.py       # sinh báo cáo HTML và PDF
bash scripts/lab1_demo_macos.sh               # chạy lại từng bước, dừng để chụp ảnh minh chứng
```

## Kết quả Lab 1

| Hạng mục | Kết quả |
|---|---|
| Smoke test | `local[2]`, 10.000 dòng, 2 partition, 5 nhóm x 2.000 |
| Thay đổi cá nhân | 10 nhóm x 1.000, đã khôi phục mã mặc định |
| Khảo sát dữ liệu | 17.544 dòng, 17 cột, biến mục tiêu `cnt` |
| E1 | `local[2]` nhanh hơn `local[1]` khoảng 1,7 đến 1,8 lần, không đạt 2 lần |
| E2 | Ba ô kết quả Spark khớp với tính lại bằng Python thuần |

Báo cáo, JSON, log, hình và ảnh minh chứng nằm trong `reports/lab1/`.

## Dữ liệu, nguồn và giấy phép

Dùng **dữ liệu mô phỏng** có sẵn trong Starter (`data/raw/hour.csv`, 17.544 dòng, seed 2026). Chi tiết tại `data/PROVENANCE.md`. Schema theo UCI Bike Sharing: Fanaee-T, H. (2013), DOI 10.24432/C5W894, CC BY 4.0.

## Phân định mã nguồn

| Loại | Tệp |
|---|---|
| Có sẵn trong Starter, không sửa | `scripts/common.py`, `scripts/lab1_smoke.py`, `scripts/generate_data.py`, các tệp `lab2_*` đến `lab4_*`, `requirements.txt`, `data/raw/hour.csv` |
| Chép theo đề (Bước 6.3) | `scripts/lab1_explore.py` |
| Tự viết | `scripts/lab1_e1_parallel.py`, `scripts/lab1_e2_query.py`, `scripts/lab1_report.py`, `requirements-extra.txt`, README này, `data/PROVENANCE.md` |
| Có AI hỗ trợ (Claude Code) | `scripts/lab1_figures.py` (vẽ hình), `scripts/lab1_demo_macos.sh` (script demo), phần lệnh cài đặt/chạy trên macOS |

Commit đầu tiên của kho là Starter nguyên trạng, nên `git diff` từ commit đó cho thấy đúng phần đã thêm.

## Hạn chế

- Dữ liệu mô phỏng, phân phối khác dữ liệu UCI thật; không dùng để kết luận về hành vi người dùng.
- `local[2]` chạy trong một JVM trên một máy, không phải cluster.
- Thời gian ở E1 đo trên một máy, dao động vài phần trăm giữa các lần chạy.

## Đóng góp

Bài làm cá nhân của học viên B26CHKH069. Có sử dụng Claude Code để: chuyển lệnh Windows sang macOS, vẽ hình, script demo.
