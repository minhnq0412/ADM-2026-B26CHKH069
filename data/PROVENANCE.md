# Dữ liệu đầu vào

## Nguồn đang dùng cho cả bốn Lab: Phương án A, dữ liệu mô phỏng

| Mục | Giá trị |
|---|---|
| Tệp | `data/raw/hour.csv` |
| Loại | Dữ liệu **mô phỏng** (synthetic), không phải quan sát thực tế |
| Cách tạo | `scripts/generate_data.py`, seed = 2026, có sẵn trong gói `ADM_Local_Spark_Starter.zip` |
| Khoảng thời gian | 2011-01-01 00:00 đến 2012-12-31 23:00, theo giờ |
| Số dòng / số cột | 17.544 dòng dữ liệu (không tính header), 17 cột |
| Kích thước | 1.260.317 byte |
| Ngày nhận/kiểm tra | 2026-12-20 (giải nén từ Starter, không chạy lại generator) |
| Thay đổi đã thực hiện | Không có. Tệp giữ nguyên như trong Starter. |
| Giấy phép | Mã và dữ liệu Starter do giảng viên cung cấp cho học phần; schema mô phỏng theo UCI Bike Sharing (CC BY 4.0). |

Dữ liệu mô phỏng chỉ phục vụ học kỹ thuật. Không suy rộng kết quả từ dữ liệu này thành kết luận về hành vi người dùng xe đạp thật. Mã hóa `season` trong generator theo tháng (12, 1, 2 là mùa 1), có thể khác cách mã hóa của bộ UCI.

Kiểm tra lại tệp:

```bash
wc -l data/raw/hour.csv          # 17545 (gồm header)
head -n 6 data/raw/hour.csv
```

Tái tạo nếu tệp bị mất (không ghi đè tệp có sẵn nếu không dùng `--force`):

```bash
.venv/bin/python scripts/generate_data.py
```

## Nguồn tham chiếu (không dùng ở Lab 1)

Bộ dữ liệu thật: Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository. DOI: 10.24432/C5W894. License: CC BY 4.0. URL: https://archive.ics.uci.edu/dataset/275/bike-sharing-dataset (17.379 dòng, 17 cột). Nếu chuyển sang nguồn này, cập nhật tệp này và giữ nhất quán cho cả bốn Lab.

`lake/scale_demo` (Lab 2) là dữ liệu nhân bản, chỉ để thử khả năng xử lý, không phải 175.440 quan sát độc lập.
