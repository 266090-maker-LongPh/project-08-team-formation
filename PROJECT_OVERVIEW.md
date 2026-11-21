# Tổng quan dự án — Project 08: Smart Team Formation Optimizer

> Môn **61FIT3AIN — Trí tuệ nhân tạo**. Tài liệu này tổng hợp bài toán, cấu trúc mã nguồn, thuật toán đã cài đặt, trạng thái hiện tại và những việc còn thiếu so với yêu cầu đề bài.
> Cập nhật: 2026-10-27, dựa trên commit `e1ae82a`.

---

## 1. Bài toán

Chia **60 sinh viên giả lập** (seed 42) thành các nhóm **3–4 người** sao cho tối ưu đồng thời 4 tiêu chí mâu thuẫn nhau:

| Ký hiệu | Thành phần | Ý nghĩa |
|---|---|---|
| `w1` | `skill_imbalance` | Chênh lệch kỹ năng trung bình (lập trình + toán + thuyết trình) **giữa** các nhóm |
| `w2` | `schedule_conflict` | Mức độ thành viên trong nhóm **không** có lịch rảnh chung (Thứ 2 → Thứ 7) |
| `w3` | `role_imbalance` | Vai trò ưa thích (`Leader`, `Coder`, `Researcher`, `Presenter`) bị trùng lặp trong nhóm |
| `w4` | `team_size_penalty` | Phạt nhóm có kích thước ngoài khoảng [3, 4] |

Hàm mục tiêu (càng **nhỏ** càng tốt):

$$J = w_1 \cdot \text{SkillImbalance} + w_2 \cdot \text{ScheduleConflict} + w_3 \cdot \text{RoleImbalance} + w_4 \cdot \text{TeamSizePenalty}$$

Đây là bài toán **tối ưu tổ hợp** — không gian trạng thái quá lớn để duyệt vét, nên dùng **tìm kiếm cục bộ (Local Search)**: Hill Climbing và Simulated Annealing. Trọng tâm học thuật là phân tích hiện tượng **kẹt ở cực tiểu địa phương** của Hill Climbing và cách Simulated Annealing thoát ra.

**Ràng buộc bắt buộc:** không dùng thư viện tối ưu bên thứ ba (SciPy, OR-Tools, PuLP…), không gọi LLM để chia nhóm, không hard-code kết quả.

---

## 2. Cấu trúc thư mục

```text
project-08-team-formation/
├── data/
│   ├── README.md               # Từ điển dữ liệu
│   ├── config.json             # Giới hạn nhóm, danh sách vai trò, khung giờ, tên 4 thành phần J
│   ├── scenarios.json          # 5 kịch bản benchmark
│   ├── students_seed42.csv     # 60 sinh viên giả lập
│   └── SHA256SUMS              # Checksum để kiểm tra tái lập dữ liệu
├── scripts/
│   ├── generate_students.py    # Sinh dữ liệu tất định theo seed
│   ├── run_experiments.py      # Chạy 450 lượt thực nghiệm + đường hội tụ -> scripts/results/*.json
│   ├── plot_results.py         # Vẽ 4 biểu đồ thực nghiệm -> scripts/figures/*.png
│   ├── results/                # Kết quả JSON đã tính sẵn
│   └── figures/                # Biểu đồ PNG đã vẽ sẵn
├── starter/
│   ├── loader.py               # Hạ tầng: đọc dữ liệu + random baseline
│   ├── student_core.py         # ★ Lõi AI: objective, hill_climbing, simulated_annealing
│   └── app.py                  # Giao diện Streamlit
├── tests/
│   └── test_project_08_sanity.py
├── requirements.txt            # streamlit, numpy, pandas, matplotlib, pytest (đã pin, Python 3.11)
└── AGENTS.md / CLAUDE.md       # Hướng dẫn cho AI coding agent
```

### Phân vai các module

| File | Vai trò | Ai viết |
|---|---|---|
| `starter/loader.py` | `load_config`, `load_scenarios`, `load_students`, `load_all`, `find_scenario`, `students_by_id`, `random_baseline` | Có sẵn (hạ tầng) |
| `starter/student_core.py` | `objective`, `hill_climbing`, `simulated_annealing` | **Sinh viên — phần chấm điểm** |
| `starter/app.py` | Dashboard: chọn kịch bản, kéo trọng số, chạy tối ưu, so với baseline | Khung có sẵn, sinh viên mở rộng |
| `scripts/generate_students.py` | Sinh CSV giả lập, ghi lại `SHA256SUMS` | Có sẵn |

---

## 3. Dữ liệu

### 3.1. `students_seed42.csv` (60 dòng)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `student_id` | str | `S001` … `S060` |
| `programming`, `mathematics`, `presentation` | int | 1–10 |
| `preferred_role` | str | `Leader` / `Coder` / `Researcher` / `Presenter` |
| `availability_vector` | str | 6 ký tự `0/1` cho Mon…Sat; ai cũng rảnh ít nhất 1 buổi |

### 3.2. `scenarios.json` — 5 kịch bản

| ID | Trọng số `w1/w2/w3/w4` | Mục đích |
|---|---|---|
| `P08-SKILL-PRIORITY` | 0.7 / 0.1 / 0.1 / 0.1 | Ưu tiên cân bằng kỹ năng |
| `P08-SCHEDULE-PRIORITY` | 0.1 / 0.7 / 0.1 / 0.1 | Ưu tiên trùng lịch rảnh |
| `P08-ROLE-PRIORITY` | 0.1 / 0.1 / 0.7 / 0.1 | Ưu tiên đa dạng vai trò |
| `P08-WEIGHT-TRADEOFF` | 0.25 × 4 | Mốc cho **thí nghiệm bắt buộc**: đổi trọng số và báo cáo đánh đổi |
| `P08-HC-LOCAL-OPTIMUM` | 1 / 0 / 0 / 0 | Fixture 2 nhóm × 4 người mà HC (swap 1-1) **chắc chắn bị kẹt** |

**Fixture cực tiểu địa phương:** `team_local_a = [S026, S044, S002, S016]`, `team_local_b = [S009, S011, S036, S012]`. Chênh lệch tổng kỹ năng = 11; mọi 16 phép swap 1-1 đều giữ nguyên hoặc làm tệ hơn. Swap 2-2 `{S026, S044} ↔ {S009, S011}` hạ chênh lệch xuống 1.

---

## 4. Lõi AI đã cài đặt (`starter/student_core.py`)

### 4.1. Biểu diễn trạng thái

- Phân nhóm: `Dict[str, List[str]]` — `{team_id: [student_id, …]}`
- Trọng số: `{"w1": …, "w2": …, "w3": …, "w4": …}`

### 4.2. Hàm mục tiêu `objective(teams, students_by_id, config, weights)`

Kiểm tra đầu vào (nhóm rỗng, sinh viên trùng, ID lạ → `ValueError`), sau đó tính 4 thành phần, **đều chuẩn hóa về [0, 1]**:

| Thành phần | Công thức trong code |
|---|---|
| `skill_imbalance` | Với mỗi nhóm lấy trung bình của tổng 3 kỹ năng mỗi người; lấy **độ lệch chuẩn** các giá trị này giữa các nhóm, chia cho `3 × (10 − 1) / 2 = 13.5` |
| `schedule_conflict` | Với mỗi cặp thành viên: `1 − |A ∧ B| / |A ∨ B|` (1 − hệ số Jaccard của vector rảnh); trung bình theo cặp, rồi trung bình theo nhóm |
| `role_imbalance` | Mỗi nhóm: `(n − số vai trò khác nhau) / n`; trung bình theo nhóm |
| `team_size_penalty` | Mỗi nhóm: `max(3 − n, n − 4, 0) / 3`; trung bình theo nhóm |

### 4.3. Hill Climbing

- **Steepest-descent**: mỗi vòng thử **mọi** swap 1-1 giữa mọi cặp nhóm, chọn swap giảm J nhiều nhất.
- Chỉ chấp nhận cải thiện **nghiêm ngặt** (`cost < best − 1e-12`); dừng khi không còn láng giềng tốt hơn hoặc hết `max_iterations = 1000`.
- Khởi tạo: dùng `initial_teams` nếu có, ngược lại xáo trộn ngẫu nhiên bằng `random.Random(seed)`.

### 4.4. Simulated Annealing

- Láng giềng: chọn ngẫu nhiên 2 nhóm và 1 người mỗi nhóm để swap.
- Chấp nhận theo **Metropolis**: luôn nhận nếu `ΔJ ≤ 0`, ngược lại nhận với xác suất `exp(−ΔJ / T)`.
- Lịch làm nguội hình học: `T₀ = 0.05`, `α = 0.995`, `T_k = T₀ · α^k`; `max_iterations = 1000`.
- Lưu và trả về **nghiệm tốt nhất từng gặp** (không phải trạng thái cuối).

---

## 5. Kết quả đo nhanh (đã chạy kiểm chứng)

**Fixture `P08-HC-LOCAL-OPTIMUM`** (`w1 = 1`):

| Thuật toán | J |
|---|---|
| Trạng thái ban đầu | 0.1019 |
| Hill Climbing | 0.1019 — **kẹt, không di chuyển** |
| Simulated Annealing (seed 0–4) | 0.0093 — **thoát được** (tương ứng chênh lệch 1) |

**Toàn bộ 60 sinh viên**, khởi đầu từ `random_baseline(seed=42)`:

| Kịch bản | Cỡ nhóm | Baseline | HC (thời gian) | SA (thời gian) |
|---|---|---|---|---|
| WEIGHT-TRADEOFF | 3 | 0.3085 | 0.1067 (~10 s) | 0.1701 (~0.1 s) |
| WEIGHT-TRADEOFF | 4 | 0.3163 | 0.1340 (~10 s) | 0.1902 (~0.2 s) |
| SKILL-PRIORITY | 3 | 0.2627 | 0.0658 (~12 s) | 0.0891 (~0.2 s) |
| SKILL-PRIORITY | 4 | 0.2557 | 0.0652 (~10 s) | 0.1039 (~0.2 s) |

Nhận xét: trên dữ liệu đầy đủ, SA với 1000 bước **tệ hơn** HC — SA mới chỉ thử 1000 láng giềng, còn HC duyệt hàng nghìn swap mỗi vòng.

### 5.1. Thí nghiệm có hệ thống (`scripts/`)

`python scripts/run_experiments.py` (450 lần chạy, ~5 phút với 10 tiến trình) → `scripts/results/*.json`; `python scripts/plot_results.py` → `scripts/figures/*.png` (đã chèn vào slide 7–10 và báo cáo cuối kỳ).

| Thí nghiệm | Thiết lập | Kết quả |
|---|---|---|
| So sánh nhiều seed | 4 kịch bản × {Random, HC, SA 1k, SA 20k} × 10 seed, nhóm 4 người | HC và SA 20k giảm J 52–68% so với random; SA 20k ngang HC (chênh ≤ 0,01) nhưng nhanh ~2,5× (6,6 s so với 16,4 s/lần) |
| Quét trọng số | w1, w2, w3 lần lượt từ 0→1 (bước 0,1), hai trọng số còn lại chia đều phần còn lại; SA 20k, 5 seed | Tăng trọng số nào thì thành phần đó giảm, các thành phần khác tăng; `schedule_conflict` khó giảm nhất (thấp nhất ~0,27) |
| Quét số bước SA | 500 → 50 000 bước, α co giãn để nhiệt độ cuối như nhau; 5 seed | SA vượt HC từ ~50k bước |
| Quét T₀ | 10⁻⁴ → 1 (17 điểm, log), 20k bước; 5 seed | T₀ ≳ 0,01 làm J tăng mạnh; T₀ ≈ 0,001 tốt nhất → **T₀ = 0,05 mặc định là quá nóng** |
| Hội tụ | J theo số lần gọi `objective` | HC giảm đều; SA chậm lúc đầu rồi giảm nhanh khi nguội; trên fixture HC đứng yên ở 0,102, SA xuống 0,009 |

`w4` (`team_size_penalty`) không được quét vì luôn bằng 0 (xem mục 7).

---

## 6. Trạng thái so với yêu cầu đề bài

### Giữa kỳ — AI Core (40%)

| Yêu cầu | Trạng thái |
|---|---|
| `objective` với 4 thành phần | ✅ Đã cài đặt |
| `hill_climbing` (swap 1-1) | ✅ Đã cài đặt (steepest-descent) |
| `simulated_annealing` (Metropolis + làm nguội hình học) | ✅ Đã cài đặt |
| Demo HC kẹt / SA thoát trên fixture | ✅ Có test tự động và biểu đồ hội tụ (`scripts/`) |
| Thí nghiệm đánh đổi trọng số (`P08-WEIGHT-TRADEOFF`) | ✅ Quét liên tục w1–w3, nhiều seed (`scripts/`) |
| Slide `presentation.pdf` | ✅ Đã xuất PDF (`slides/61FIT3AIN-TUT01_G06_P08_midterm_slides.pdf`) |

### Cuối kỳ — AI Product (50%)

| Yêu cầu | Trạng thái |
|---|---|
| Slider cỡ nhóm và `w1..w4`, chọn kịch bản | ✅ Có |
| So sánh với random baseline | ⚠️ Chỉ hiển thị số J, chưa so sánh trực quan song song |
| Upload cohort tùy chỉnh | ❌ Chưa có |
| Biểu đồ radar/bar kỹ năng, ma trận lịch rảnh | ❌ Chưa có |
| Đường hội tụ J theo vòng lặp | ⚠️ Thuật toán đã ghi lịch sử J (`history=`), có biểu đồ tĩnh; chưa hiển thị trong app |
| Báo cáo IEEE `report.docx` | ✅ Đã hoàn thiện (`report/61FIT3AIN-TUT01_G06_P08_report.docx`) |

---

## 7. Vấn đề kỹ thuật phát hiện khi review

1. ~~3 test `test_student_core_is_not_implemented` fail~~ → đã thay bằng test thật cho `objective`, `hill_climbing`, `simulated_annealing` (gồm HC kẹt / SA thoát trên fixture). Hiện **22/22 test pass**.
2. **HC chậm (~10 s)**: mỗi láng giềng tính lại toàn bộ `objective` trên 60 người. Có thể tính delta chỉ cho 2 nhóm bị swap.
3. **Tham số SA mặc định chưa tối ưu**: 1000 bước là quá ít cho 60 người và T₀ = 0,05 quá nóng (mục 5.1). Mặc định chưa được đổi để không làm lệch số liệu đã báo cáo.
4. ~~Thuật toán chưa trả về lịch sử J~~ → đã thêm tham số `history`; SA nhận thêm `initial_temperature`, `cooling_rate`.
5. `team_size_penalty` thực tế luôn bằng 0 vì 60 chia hết cho 3 và 4 và swap 1-1 không đổi kích thước nhóm.
6. `team_size` bị bỏ qua khi truyền `initial_teams`.
7. `import random` đặt trong thân hàm (trái với quy ước import ở đầu file).
8. Yêu cầu môi trường **Python 3.11**: `numpy==1.26.4` không có wheel dựng sẵn cho Python 3.13 nên cần tạo virtualenv bằng Python 3.11.

---

## 8. Cách chạy

```bash
# Tạo và kích hoạt môi trường ảo Python 3.11
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

pytest tests/                                   # chạy 22/22 test
streamlit run starter/app.py                    # mở dashboard
python scripts/plot_results.py                  # vẽ lại 4 biểu đồ thực nghiệm
python scripts/run_experiments.py --workers 8   # chạy lại toàn bộ 450 lượt thực nghiệm
python scripts/generate_students.py --seed 42   # tái tạo CSV (giống hệt bản commit)
```

---

## 9. Tài liệu tham khảo

1. S. Kirkpatrick, C. D. Gelatt, M. P. Vecchi, "Optimization by simulated annealing," *Science*, 1983.
2. S. Russell, P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., 2020, tr. 120–145.
3. V. Černý, "Thermodynamical approach to the traveling salesman problem," *JOTA*, 1985.
