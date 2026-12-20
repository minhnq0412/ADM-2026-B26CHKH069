#!/usr/bin/env bash
# LAB 1 trên macOS: chạy lần lượt từng bước để chụp ảnh minh chứng.
# Cách dùng (tại thư mục gốc dự án, trong Terminal.app):  bash scripts/lab1_demo_macos.sh
# Sau mỗi bước: nhấn Enter -> con trỏ thành hình máy ảnh -> click vào cửa sổ Terminal.
# Ảnh lưu tại reports/lab1/evidence/. Nhấn Esc nếu muốn bỏ qua ảnh của bước đó.
# AUTO=1 bash scripts/lab1_demo_macos.sh: tự chụp vùng cửa sổ Terminal phía trước, không cần bấm phím
# (Terminal cần quyền Screen Recording trong System Settings > Privacy & Security).
set -u
cd "$(dirname "$0")/.."
export JAVA_HOME="${JAVA_HOME_17:-/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home}"
export PATH="$JAVA_HOME/bin:$PATH"
EVI=reports/lab1/evidence
mkdir -p "$EVI"
PY=.venv/bin/python

shot() {
  echo
  if [ "${AUTO:-0}" = 1 ]; then
    sleep 1
    # bounds trả về "trái, trên, phải, dưới"; screencapture -R cần "x,y,rộng,cao"
    b=$(osascript -e 'tell application "Terminal" to get bounds of front window' | tr -d ' ')
    IFS=, read -r l t r d <<< "$b"
    screencapture -x -R"$l,$t,$((r - l)),$((d - t))" "$EVI/$1.png"
    clear
    return
  fi
  read -r -p ">>> [$1] Nhấn Enter rồi click vào cửa sổ Terminal để chụp..." _
  screencapture -i -W -o "$EVI/$1.png" && [ -f "$EVI/$1.png" ] && echo "Đã lưu $EVI/$1.png" \
    || echo "Không chụp được, hãy dùng Cmd+Shift+4, Space, click cửa sổ rồi đổi tên thành $1.png"
  read -r -p ">>> Nhấn Enter để sang bước tiếp theo..." _
  clear
}

run() { echo "\$ $*"; "$@"; }

clear
echo "Bước 1. Kiểm tra Java / Python / PySpark / JAVA_HOME"
run sw_vers
run sysctl -n machdep.cpu.brand_string
echo "\$ RAM (GB): $(( $(sysctl -n hw.memsize) / 1073741824 ))"
run python3.11 --version
run java -version
echo "\$ echo \$JAVA_HOME"; echo "$JAVA_HOME"
run which java
run $PY --version
run $PY -c "import pyspark; print('PySpark', pyspark.__version__)"
shot 01_versions

echo "Bước 2. Thư mục dự án và venv"
run pwd
run ls -la
run ls .venv/bin | head -8
run cat requirements.txt
shot 02_project_venv

echo "Bước 3. Smoke test (mặc định 5 nhóm)"
run $PY scripts/lab1_smoke.py
run $PY -m json.tool --compact reports/lab1_environment.json
shot 03_smoke_5groups

echo "Bước 5. Thay đổi cá nhân: 5 -> 10 nhóm (1.000 bản ghi/nhóm)"
sed -i '' -e "s/F.col('id') % 5)/F.col('id') % 10)/" \
          -e "s/len(result\['groups'\]) == 5/len(result['groups']) == 10/" \
          -e "s/c == 2000 for/c == 1000 for/" scripts/lab1_smoke.py
run git --no-pager diff --stat scripts/lab1_smoke.py
run $PY scripts/lab1_smoke.py
shot 04_smoke_10groups
echo "Khôi phục mã mặc định:"
run git checkout scripts/lab1_smoke.py
$PY scripts/lab1_smoke.py > /dev/null 2>&1
run git --no-pager diff --stat scripts/lab1_smoke.py
echo "(không có diff = đã khôi phục)"
shot 05_smoke_restored

echo "Bước 6.2. Kiểm tra tệp đầu vào"
run ls -la data/raw/hour.csv
run head -n 6 data/raw/hour.csv
run wc -l data/raw/hour.csv
shot 06_input_file

echo "Bước 6.3. lab1_explore.py (phần 1: printSchema)"
$PY scripts/lab1_explore.py > /tmp/lab1_explore_out.txt 2>&1
echo "\$ $PY scripts/lab1_explore.py"
sed -n '1,/^+-------+----------+/p' /tmp/lab1_explore_out.txt
shot 07_explore_schema

echo "Bước 6.3. lab1_explore.py (phần 2: show, số dòng/cột, describe)"
sed -n '/^+-------+----------+/,$p' /tmp/lab1_explore_out.txt
shot 08_explore_stats

echo "E1. local[1] và local[2]"
run $PY scripts/lab1_e1_parallel.py
shot 09_e1_parallel

echo "E2. Truy vấn tự thiết kế và kiểm chứng"
echo "\$ $PY scripts/lab1_e2_query.py   (bỏ phần explain, giữ bảng kết quả)"
$PY scripts/lab1_e2_query.py 2>&1 | sed -n '/^+----------+/,$p'
shot 10_e2_query

echo "Hoàn tất. Ảnh đã lưu trong $EVI:"
ls -1 "$EVI"
