# Ứng dụng GA và Ant Colony Optimization cho bài toán Knapsack 0/1

Chương trình giải bài toán cái túi 0/1 bằng hai thuật toán tự cài đặt: giải thuật di truyền (GA) và tối ưu đàn kiến (ACO). Giao diện Tkinter cho phép nhập dữ liệu, chỉnh tham số, chạy từng thuật toán hoặc cả hai, xem biểu đồ hội tụ và đối chiếu kết quả với nghiệm tối ưu tính bằng quy hoạch động.

## Thành viên và phân công

| Thành viên | MSSV | Phụ trách |
|---|---|---|
| Nguyễn Ngọc Phương Nguyên | 31251028184 | `ga.py` |
| Lê Mai Thy | 31251027697 | `data.py`, `aco.py` |
| Võ Thu Ngân | 31251021751 | `main.py`, `analytics.py` |
| Thái Thị Ngọc Oanh | 31251022937 | `ga_operator.py`, `thực nghiệm nâng cao, lịch sử thực thi(main.py)` |

## Cấu trúc thư mục

| Tệp | Nội dung |
|---|---|
| `main.py` | Giao diện chính (Tkinter + biểu đồ matplotlib) |
| `ga.py` | Giải thuật di truyền: mã hóa nhị phân, hàm phạt, chọn lọc Roulette và Tournament, lai 1 điểm, 2 điểm, Uniform, đột biến lật bit, Elitism |
| `aco.py` | Tối ưu đàn kiến: pheromone trên từng món, heuristic giá trị / khối lượng, bay hơi và cộng pheromone cho nghiệm tốt |
| `data.py` | Sinh bộ dữ liệu test, đọc và ghi tệp CSV |
| `analytics.py` | Quy hoạch động tìm nghiệm tối ưu, thống kê nhiều lần chạy, lưu và xuất lịch sử |
| `operator.py` | Các toán tử lai ghép và đột biến của GA viết thành module riêng |
| `data_nho.csv`, `data_vua.csv`, `data_lon.csv` | Ba bộ dữ liệu test: 10, 50 và 200 món |
| `lich_su_chay.jsonl` | Kết quả các lần chạy thử, mỗi dòng một lần chạy |

## Cài đặt

Cần Python 3.10 trở lên. Thư viện ngoài duy nhất là matplotlib, dùng để vẽ biểu đồ:

```bash
pip install matplotlib
```

Tkinter có sẵn trong bộ cài Python trên Windows và macOS. Trên Linux, nếu thiếu thì cài thêm gói `python3-tk`.

GA và ACO được viết bằng Python thuần, không dùng thư viện GA, ACO hay NumPy.

## Chạy chương trình

```bash
python main.py
```

Giao diện gồm 7 khối, cuộn từ trên xuống:

1. **Dữ liệu đầu vào:** nhập sức chứa, thêm, sửa (nhấp đúp vào dòng), xóa món; nút Random; mở tệp CSV; ba nút tạo nhanh bộ 10, 50, 200 món. Bấm Undo hoặc Ctrl+Z để hoàn tác.
2. **Cấu hình thuật toán:** chỉnh tham số GA và ACO, rồi bấm Chạy GA, Chạy ACO hoặc Chạy cả 2 thuật toán.
3. **Kết quả:** tổng giá trị, khối lượng, thời gian, số món được chọn của từng thuật toán; nút Xuất kết quả ra CSV. Trong bảng món, món GA chọn tô hồng, ACO chọn tô tím, cả hai cùng chọn tô xanh.
4. **Trực quan:** biểu đồ giá trị tốt nhất theo từng thế hệ / vòng lặp của cả hai thuật toán.
5. **Phân tích chi tiết:** nghiệm tối ưu tính bằng quy hoạch động (khi khối lượng và sức chứa là số nguyên), phần trăm đạt tối ưu, mức dùng sức chứa và bộ lọc danh sách món đã chọn.
6. **Thực nghiệm:** chạy mỗi thuật toán từ 1 đến 30 lần với seed tăng dần, thống kê giá trị tốt nhất, trung bình, kém nhất, độ lệch chuẩn, thời gian trung bình và số lần đạt tối ưu; xuất được CSV.
7. **Lịch sử:** mọi lần chạy được tự lưu vào `history/lich_su_chay.jsonl`, xem 50 lần gần nhất và xuất toàn bộ ra CSV.

## Tham số mặc định trên giao diện

| GA | Giá trị | ACO | Giá trị |
|---|---|---|---|
| Kích thước quần thể | 50 | Số kiến | 30 |
| Số thế hệ | 100 | Số vòng lặp | 150 |
| Tỉ lệ đột biến | 0.02 | Alpha (α) | 1 |
| Tỉ lệ lai ghép | 0.8 | Beta (β) | 5 |
| Số cá thể đấu giải | 3 | Rho (ρ) | 0.1 |
| Số cá thể ưu tú | 1 | Q | 1 |
| Hệ số phạt | 2 | Pheromone ban đầu | 1 |
| Chọn lọc | tournament | Pheromone tối thiểu | 0.01 |
| Lai ghép | one_point | Seed | 42 |
| Seed | 42 | | |

Cùng seed và cùng tham số thì kết quả chạy lại luôn giống nhau. Để trống ô seed thì mỗi lần chạy sẽ ra kết quả khác.

## Dữ liệu và định dạng CSV

Ba bộ dữ liệu test được sinh bởi `data.py` với seed cố định: khối lượng nguyên từ 1 đến 30, giá trị nguyên từ 10 đến 100, sức chứa bằng 40% tổng khối lượng.

| Bộ | Số món | Seed | Sức chứa |
|---|---|---|---|
| Nhỏ | 10 | 1 | 52 |
| Vừa | 50 | 2 | 348 |
| Lớn | 200 | 3 | 1201 |

Chạy `python data.py` để tạo lại ba tệp này trong thư mục `data/`.

Tệp CSV có dạng: dòng đầu là sức chứa, dòng hai là tiêu đề cột, các dòng sau mỗi dòng một món.

```csv
suc_chua,52
ten,khoi_luong,gia_tri
Món 1,5,82
Món 2,28,18
```

Chương trình cũng đọc được tệp Excel dùng dấu chấm phẩy và dấu phẩy thập phân (ví dụ `Món 1;2,5;82`).

## Gọi thuật toán từ code

Cả hai thuật toán có cùng cách gọi `solve(items, capacity, params)`:

```python
import data, ga, aco

items, capacity = data.load_csv("data_vua.csv")

kq_ga = ga.solve(items, capacity, {"generations": 100, "seed": 42})
print(kq_ga["total_value"], kq_ga["runtime"])

kq_aco = aco.solve(items, capacity, {"n_ants": 30, "beta": 5, "seed": 42})
print(kq_aco["value"], kq_aco["time"])
```

`ga.solve` trả về `best_solution`, `selected_items`, `total_value`, `total_weight`, `runtime`, `history`. `aco.solve` trả về `solution`, `value`, `weight`, `time` và `history` (gồm hai danh sách `best`, `avg`); giao diện tự chuyển kết quả ACO về cùng định dạng với GA.

## Kết quả mẫu

Chạy với tham số mặc định trên giao diện, seed 42:

| Bộ | Tối ưu (DP) | GA | ACO |
|---|---|---|---|
| Nhỏ (10 món) | 418 | 418, 0,07 giây | 418, 0,05 giây |
| Vừa (50 món) | 2062 | 2062, 0,26 giây | 2060, 0,81 giây |
| Lớn (200 món) | 7919 | 7837, 0,91 giây | 7919, 8,23 giây |

Thời gian phụ thuộc vào máy chạy.
