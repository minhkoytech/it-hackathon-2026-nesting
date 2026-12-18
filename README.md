# IT Hackathon 2026 - Xếp mảnh rập lên vải (bản thử nghiệm)

Bản nghiên cứu sơ khởi: checker chính xác, solver nền (baseline), solver dùng động cơ sparrow, công cụ đo trên bộ train
và công cụ chuyển đáp án sang định dạng trang demo của cuộc thi.

> **Lưu ý thể lệ (Điều 9, 10, 22):** mã vòng chung kết phải viết trong 24 giờ thi. Mã này chỉ dùng lại được
> nếu đã công khai trước 26/12/2026 và khai báo, và phần đó không được tính điểm sáng tạo/kỹ thuật.
> Mã được viết với sự hỗ trợ của Claude (Anthropic) - nhớ khai báo công cụ AI.
> sparrow (MIT) và jagua-rs (MPL-2.0) là mã nguồn mở của bên thứ ba - phải khai báo nếu dùng.

## Tóm tắt kết quả

Đo trên 20 bộ train (`set_000000` … `set_000950`, cách nhau 50), tấm vải 6000 × 1500 mm, khe ≥ 1 mm, tối đa 2 phút
mỗi bộ. Chi tiết ở mục **Kết quả** bên dưới.

### Hiện tại

\- **v16** (v15, pha 2 xét bỏ nén từ giây 6 thay vì 12) là bản hiện tại. 40 bộ train: **812 bộ** (v15: 810), trung bình
**80,6 giây**, lâu nhất 104,5 giây, 40/40 hợp lệ; 20 bộ đo chính: **401 bộ**, dùng 83,7% vải. Hơn v15 2 bộ là trong mức may rủi.
Xem cuối mục **v13 và v14: bỏ nén giữa chừng**.\
\- **v15** (v14 + mảnh được nằm sát mép vải, pha 2 dừng ngay khi dải vừa thật, 12 giây nén cuối theo đúng hình mảnh). 40 bộ train: **810 bộ** (v13: 809), trung bình **81 giây**, 40/40 hợp lệ. 18 đầu vào lạ đều hợp lệ, lâu nhất 109,2
giây; hơn v11 ở 3 đầu vào nhiều mảnh nhỏ (`small_set_7500`: 3317 → 3354 bộ). Xem **v15: sát mép vải và hình mảnh chính xác**.\
\- **v14** (v13 với hai luật dừng sớm chịu được dải nén nhanh). Số bộ như v12, trung bình ~83 giây trên 40 bộ train, và không
bỏ nhầm ở các đầu vào lạ đã thử. Xem **v13 và v14: bỏ nén giữa chừng**.\
\- **v13** (v12 + bỏ nén giữa chừng khi chắc chắn không kịp). Thêm 21/40 bộ đề xong sớm hơn ~18 giây (trung bình ~82 giây
thay vì ~90), nhưng có thể bỏ nhầm ở đầu vào lạ có dải nén nhanh; v14 sửa chỗ này.\
\- **v12** (v11 + dừng pha 2 sớm khi thêm 1 bộ là không thể). Số bộ như v11 (40 bộ train: 811 so với 809,
chênh lệch là may rủi của pha 1), nhưng 19/40 bộ đề xong ở ~73 giây thay vì ~104: trung bình **89 giây** thay vì 104, lâu nhất
105 giây. Đề phân định hoà điểm bằng thời gian chạy. Xem **v12: dừng sớm**.\
\- **v11** (v9 + sparrow bản SIMD + các hằng số của sparrow chỉnh lại). Chạy xen kẽ với v10 trên 40 bộ train
chưa dùng để chỉnh các hằng số: **809 bộ** (v10: 807), "bộ lẻ" **+0,46% ± 0,14%**, hơn ở 28/40 bộ đề, 40/40 hợp lệ, ≤ 105
giây/bộ. Trên 20 bộ đo chính vẫn **397 bộ** (82,8% vải) nhưng 409,07 bộ lẻ (v10 407,40, v9 406,00). Xem **v10 và v11**.\
\- **Cần build lại sparrow** (bản thường và bản SIMD) với patch mới để có v11. Bản sparrow cũ vẫn chạy, nhưng solver tự dùng
cách của v9.\
\- **v9** (v8 + pha 2 nén cả tấm vải một lúc): trên 20 bộ chưa từng dùng để chỉnh **406 bộ**, v8 được 403; trên 20 bộ đo chính
**397 bộ**, v8 được 393 và 394 (hai lần chạy). Xem **v9**.\
\- **v8** (sparrow + xếp theo khối): **393 bộ** (chạy lại được 394), dùng trung bình ~82% vải, ≤ 108 giây/bộ, 20/20 đáp
án hợp lệ.\
\- So với solver nền (xếp tham lam, 342 bộ, 71,5%): v9 **+55 bộ**.\
\- Đã thử thêm 18 đầu vào lạ trong giới hạn của đề (hình tròn, 256 đỉnh, 40 mảnh/bộ, mảnh nhỏ/to hơn train ×0,4 đến ×4)
và máy ít luồng: đều hợp lệ, với v9 ≤ 107,3 giây. Sửa 2 chỗ: khối nhiều mảnh hơn khi mảnh nhỏ (vuông + tam giác 40 mm: 2700 → 3208
bộ), và máy 8 luồng không còn dừng ở giây 44 (10 bộ, 6 luồng: 213 → 216, v9 và v11: **221**). Với v11 cả 18 đầu vào vẫn hợp lệ,
≤ 106,8 giây. Xem **Đầu vào lạ và máy yếu**.\
\- Máy chưa build sparrow: trước đây lệnh thi bị lỗi và không ghi đáp án; giờ solver lùi về Model 2 theo NOTE (`set_000000`:
29 bộ, đủ sparrow 30). Xem **Khi không có sparrow**.

### Các bước tăng chính

| Phiên bản | Tổng n | Vải dùng TB |
|---|---|---|
| Solver nền (4 góc xoay) | 342 | 71,5% |
| sparrow v1: thử nhiều số bộ song song | 363 | 75,8% |
| sparrow v5: mức sàn, dừng sớm, lượt "nối" | 370 | 77,3% |
| sparrow v6: **xếp theo khối** rồi ghép dọc tấm vải | 390 | 81,4% |
| v8: nhắm thẳng n+1 bộ, trượt các khối sát nhau | 393 | 81,9% |
| v9: nén cả tấm vải ở nhiều vùng song song | 397 | 82,8% |
| v11: sparrow bản SIMD, các hằng số của sparrow chỉnh lại | 397 | 82,8% |
| v12: v11 + dừng sớm khi không thể thêm bộ (nhanh hơn ~15 s/bộ) | 400\* | 83,6% |
| v13: v12 + bỏ nén giữa chừng khi không kịp (nhanh hơn ~9 s/bộ) | 398\* | 83,1% |
| v14: v13, luật dừng sớm chịu được dải nén nhanh (nhanh hơn ~8 s/bộ) | 398\*\* | 83,3% |
| v15: v14 + sát mép vải, 12 giây nén cuối theo đúng hình mảnh | 399\* | 83,3% |
| **v16**: v15, xét bỏ nén từ giây 6 thay vì 12 | **401**\* | **83,7%** |

\* v12-v16 xếp khối như v11 (từ v15 mảnh được nằm sát mép vải); chênh vài bộ giữa các lần chạy là may rủi của pha 1 (v12 chạy
lại: 398 bộ, 83,3%).\
\*\* v14 không chạy riêng trên 20 bộ này: số tính từ lần chạy lại v12, xem **v13 và v14: bỏ nén giữa chừng**.

Bước tăng lớn nhất là xếp theo khối (v6, +20 bộ). v10 và v11 không thêm bộ nào trên 20 bộ đo chính, nhưng xếp dày hơn ~0,8%
(406,00 → 409,07 bộ lẻ), và trên 20 bộ chưa dùng để chỉnh thì thêm được bộ (406 → 412, qua nhiều lần đo).

### Đã thử nhưng không giữ

\- Giữa v8 và v9 đã thử nhiều hướng: gộp khối, đổi lịch các pha, khởi động lại, cài đặt sparrow, lấp lỗ, khối tuần hoàn, giới hạn
góc xoay, sparrow bản SIMD, ghép xen khối cùng cỡ, trượt từng mảnh. Tất cả nằm trong mức may rủi ±1 bộ. (Bản SIMD sau đó được
giữ ở v10: đo bằng "bộ lẻ" trên nhiều bộ hơn thì nó có lợi.)\
\- Sau v9: khối chỉ một loại mảnh, nhân bản đoạn nén tốt nhất của dải, đổi chỗ hai mảnh lớn khi nén cả dải: không lợi.\
\- Sau v11: dò một bước quanh các hằng số của v11, khối to hơn (40, 55 mảnh), nén cả dải bằng nhiều lượt sparrow song song,
đều không lợi; cách riêng cho mảnh dài, hẹp thì chưa đáng làm. Xem **Đã thử sau v11**.\
\- Sau v15: cho pha 1 (xếp khối) chạy 12 giây cuối theo đúng hình mảnh như pha 2 thì khối chỉ ngắn hơn 0,06%, trong khi chia
lượt xếp khối làm hai có vẻ còn mất nhiều hơn thế. Xem cuối mục **v15**.\
\- Chạy lại v8 không đổi gì đã lệch 393 ↔ 394, nên hơn kém 1 bộ chưa phải là cải tiến.

### Theo NOTE của nhóm và AI

\- Model 1 (Bottom-Left) **316** bộ, Model 2 (BLF + Best-Fit + multi-start + SA) **381**, Model 3 (Model 2 + XGBoost)
**382**: đều kém v8.\
\- Học máy (XGBoost) chỉ thêm 1 bộ, trong mức may rủi. Chưa thử deep learning. Thể lệ cho phép nếu thư viện/mô hình công
khai, có khai báo và không dùng mạng lúc chấm, nhưng phép đo trần dưới đây cho thấy khó tăng nhiều về số bộ.

### Giới hạn

\- **Trần diện tích** (phủ kín 100%, không thể đạt): 476 bộ.\
\- **90% vải** cần ~429 bộ (+32 so với v9): khối phải dày ~92% trong khi hiện ~84,6%, nên không thực tế.\
\- **Cho v8 chạy lâu gấp 10 lần** (1100 giây, 5 bộ sát ngưỡng): khối chỉ dày thêm ~1,2%. Trần của cách làm v8 là
~**399 bộ (~83,7%)**; v9 được 397 bộ trong 2 phút.

### Vải đang mất ở đâu

v8 chạy lại (394 bộ), tính trên tổng diện tích 20 tấm vải:

| Phần | % vải |
|---|---|
| Mảnh rập | 82,7% |
| Khoảng trống giữa các mảnh cong trong khối | 14,1% |
| Làm tròn xuống số bộ nguyên | 1,9% |
| Khe 1 mm quanh mỗi mảnh | 1,4% |
| Mối nối giữa các khối | ~0% (trượt khối sát nhau lấy lại gần hết) |

## Cài đặt

```
python -m pip install numpy scipy shapely
python -m pip install numba xgboost   # chỉ cần cho note/ (3 model theo NOTE của nhóm)
git clone https://github.com/miqua2308/ITHackathon.git dataset
```

Bộ train (1000 tệp) **không nằm trong repo này**, nên `git pull` hay `git clone` không mang nó về: mỗi máy chạy lệnh cuối ở trên
một lần. Web demo tự tải giúp khi khởi động nếu máy chưa có (cần git và mạng).

Động cơ sparrow (cần Rust). Trên Windows dùng bộ công cụ GNU; `dlltool` lấy từ llvm-tools của Rust:

```
rustup-init.exe -y --default-host x86_64-pc-windows-gnu --profile minimal
rustup component add llvm-tools
mkdir engines\llvm-dlltool
copy %USERPROFILE%\.rustup\toolchains\stable-x86_64-pc-windows-gnu\lib\rustlib\x86_64-pc-windows-gnu\bin\llvm-ar.exe engines\llvm-dlltool\dlltool.exe
git clone https://github.com/JeroenGar/sparrow.git engines\sparrow
cd engines\sparrow
git checkout 6186a79
git apply ..\..\patches\sparrow-target-width.patch
set PATH=..\llvm-dlltool;%PATH%
cargo build --release --features only_final_svg
```

File `sparrow.exe` không nằm trong repo. Nếu chưa build, `nest.solve_sparrow` vẫn chạy: nó tự lùi về Model 2 theo NOTE
(cần numba), hoặc về solver nền nếu thiếu cả numba, nhưng kém hơn (xem **Khi không có sparrow**).

`patches/sparrow-target-width.patch` là phần đội sửa trong sparrow: thêm tùy chọn `--target-width` để sparrow **dừng ngay khi dải
đã vừa tấm vải** (≤ 6000 mm) thay vì nén tiếp vô ích; nhờ vậy CPU được chuyển sang thử thêm bộ. Patch cũng thêm 2 tùy chọn chỉ
dùng để đo: `--simpl-tolerance` (đơn giản hoá hình mảnh; từ v15 solver đặt 0 ở 12 giây nén cuối) và `--concavity-cutoff` (lấp
khe hẹp; solver không dùng).

Từ v9, patch thêm `--windows N` (nén một dải dài ở N vùng song song, file mới `src/optimizer/windows.rs`) và cho sparrow xem
đồng hồ thường xuyên hơn, nên nó dừng đúng giờ. **Máy đã build sparrow từ patch cũ cần build lại**:

```
cd engines\sparrow
git checkout -- .
git apply ..\..\patches\sparrow-target-width.patch
set PATH=..\llvm-dlltool;%PATH%
cargo build --release --features only_final_svg
```

Kiểm tra: `target\release\sparrow.exe --help` phải có dòng `--windows`. `--shrink-range` và `--patience` chỉ dùng để đo.

Từ v10, solver dùng **bản sparrow SIMD** nếu đã build và CPU có AVX2 (gần như mọi máy từ 2015), vì nó thử được nhiều hơn 60-90%
mỗi giây; nếu không thì dùng bản thường. `RUSTC_BOOTSTRAP=1` cho phép rustc stable dùng tính năng `portable_simd` của nightly,
`x86-64-v3` là CPU có AVX2. Build thêm, sau bản thường (vẫn trong `engines\sparrow`):

```
set RUSTC_BOOTSTRAP=1
set RUSTFLAGS=-C target-cpu=x86-64-v3
set CARGO_TARGET_DIR=target-v3
cargo build --release --features only_final_svg,simd
```

Từ v11, patch thêm `--tune TÊN=GIÁ_TRỊ,...` để đổi các hằng số của sparrow (danh sách trong `src/tune.rs`), và solver truyền các
giá trị đã chỉnh. Kiểm tra: `target-v3\release\sparrow.exe --help` phải có dòng `--tune`. Bản build thiếu `--tune` thì solver
không dùng bản SIMD đó, và chạy như v9.

Trên Linux hoặc macOS, một lệnh làm hết các bước trên (cài Rust nếu chưa có, tải sparrow, áp patch, build bản thường và bản SIMD):

```
bash scripts/build_sparrow.sh
```

File build ra là `engines/sparrow/target/release/sparrow` và `engines/sparrow/target-v3/release/sparrow` (không có đuôi `.exe`).
Thêm `--simd` để chỉ build bản SIMD. Máy không phải x86-64 (vd. Mac chip M) thì chỉ có bản thường.

## Chạy

```
# solver mạnh (v16, xếp theo khối): solver nền làm mức sàn, sparrow xếp các khối vài bộ rồi ghép sát nhau dọc tấm vải và nén cả tấm; tổng 110 giây
python -m nest.solve_sparrow dataset/train/set_000000.json -o out/sol.json --svg out/sol.svg --time 110

# solver nền (chỉ cần Python)
python -m nest.solve dataset/train/set_000000.json -o out/sol.json --svg out/sol.svg --time 60

# kiểm tra một đáp án bất kỳ (theo đúng luật trong đề)
python -m nest.checker dataset/train/set_000000.json out/sol.json

# đo trên 20 bộ train
python scripts/bench.py --count 20 --time 30 --angles 4 --jobs 10 --tag baseline_a4
python scripts/bench_sparrow.py --count 20 --time 110 --parallel-sets 1 --tag sparrow_v9   # thêm --only set_000400 ... để chạy vài bộ
python scripts/bench_sparrow.py --tag thu --set PHASE_B_CHUNK=30   # đổi tạm một hằng số của solve_sparrow khi đo
python scripts/tune_sparrow.py --sets set_000000 set_000400 --time 50 --configs cold_5x4 inc_2x10
python scripts/bench_sparrow.py --count 10 --threads 6 --tag t6   # giả lập máy 8 luồng (6 luồng cho solver)

# đầu vào lạ trong giới hạn của đề, chạy như máy chấm: tiến trình mới, giới hạn 2 phút, rồi chấm bằng checker
python scripts/stress_inputs.py                 # ghi 18 đầu vào vào out/stress/inputs
python scripts/stress_run.py --tag stress       # thêm --only small_set_7500 ... hoặc --threads 6

# dò nhiều hằng số của sparrow cùng lúc trên khối của bộ train (không dùng 40 bộ đo); chạy dở thì chạy lại để làm tiếp
python scripts/tune_auto.py run --space wide --hours 4    # wide / fine / combo: pha 1; squeeze: pha 2
python scripts/tune_auto.py report --space wide

# test checker với ví dụ trong đề
python scripts/test_checker.py

# chuyển đáp án sang file nạp được trên trang demo
python scripts/to_site.py dataset/train/set_000000.json out/sol.json out/sol_site.json

# ablation theo NOTE: Model 1 (Bottom-Left), Model 2 (BLF + Best-Fit + multi-start + SA), Model 3 (Model 2 + XGBoost)
python scripts/ablation.py --models 1 2 3 --time 110      # 20 bộ đo, ~75 phút; chạy dở thì chạy lại để làm tiếp
python -m note.ml data --sets 120                         # tạo lại dữ liệu huấn luyện từ bộ train ngoài 20 bộ đo
python -m note.ml train                                   # huấn luyện lại 2 mô hình XGBoost -> note/models/*.json
```

## Web demo của đội

```
python web/server.py --port 8000
```

Lần chạy đầu trên máy chưa có bộ train, server tự tải nó vào `dataset/`. Nếu không tải được (không có mạng hoặc git), trang
vẫn mở, ghi rõ là thiếu dữ liệu và kèm lệnh để tự tải.

Mở http://127.0.0.1:8000 rồi:

1. **Bộ rập:** chọn 1 trong 1000 bộ train, mở tệp JSON hoặc dán JSON. Trang hiện kích thước vải, số loại mảnh, diện tích 1 bộ,
   trần theo diện tích và hình từng loại mảnh.
2. **Thuật toán:** bấm **Xếp vải** để chạy bộ giải (sparrow, 110 giây như lệnh thi). Chế độ "Nhanh" (solver nền 30 giây) đã bỏ.
3. **Kết quả:** số bộ, % dùng vải, vải thừa, thời gian, trạng thái checker; sơ đồ phóng to/kéo được, rê chuột xem mảnh,
   bấm vào mảnh để làm nổi cả bộ.
4. **Các bước thuật toán:** nhật ký từng bước của lần chạy (pha 1 xếp khối, pha 2 nén thêm bộ, kết quả), hiện trực tiếp
   khi đang chạy và được lưu theo từng lần chạy; tải về dạng .txt.
5. **Các lần chạy:** bảng so sánh các lần chạy (vd. hai lần trên cùng bộ); bấm một dòng để xem lại sơ đồ và các bước của nó,
   tải JSON đáp án hoặc JSON cho trang BTC.
6. **Chấm tệp đáp án:** tải lên một JSON đầu ra bất kỳ để chấm bằng checker; nếu sai, trang liệt kê từng vi phạm
   (mảnh ra ngoài vải, khe < 1 mm, thiếu mảnh, mảnh bị méo/lật…).
7. **Trợ lý AI** (chỉ hiện khi máy chủ gọi được Claude API, xem dưới): hỏi bằng tiếng Việt về bộ rập, thuật toán, hoặc nhờ
   xếp một bộ ("Xếp set_000250 rồi giải thích kết quả"); trang tự mở bộ đó, hiện sơ đồ trực tiếp, rồi trợ lý giải thích số bộ,
   % dùng vải, khoảng cách tới trần diện tích.

Máy chủ Python dùng NumPy và Shapely cho solver/checker (`web/requirements.txt`); giao diện là HTML/CSS/JS thuần
(`web/static/`). Mỗi lần chỉ chạy một tác vụ xếp vì thuật toán dùng gần hết nhân CPU.

### Trợ lý AI (AI agent)

`web/agent.py` là một agent trên Claude API (Messages API, tool use): mô hình Claude Opus 5.5 (`claude-opus-5-5`, thinking
thích ứng, effort `medium`) đọc câu hỏi, tự chọn gọi 2 công cụ của nhóm rồi trả lời:

- `describe_set`: thông tin một bộ rập (số loại, số mảnh/bộ, diện tích bộ, trần theo diện tích, các mảnh lớn nhất);
- `solve_set`: chạy bộ giải v16 (110 giây, chung hàng đợi với nút **Xếp vải**), trả về số bộ, % vải, vải thừa, checker và
  phần cuối nhật ký.

Sơ đồ và số liệu vẫn do bộ giải và checker tạo ra; trợ lý chỉ chọn công cụ và giải thích. Lịch sử hội thoại giữ trên máy chủ
(nhớ 50 cuộc gần nhất). Nếu Claude từ chối một yêu cầu, API tự chạy lại trên mô hình dự phòng (`fallbacks: "default"`).

Bật trợ lý: `pip install -r web/requirements.txt` (có `anthropic`), rồi cho máy chủ quyền gọi Claude API, một trong hai cách
(phí tính vào tổ chức Claude Console, không phải gói claude.ai):

```
ant auth login                      # đăng nhập Claude Console bằng trình duyệt, trên máy chạy web
$env:ANTHROPIC_API_KEY = "..."      # hoặc khóa API (máy chủ deploy như Render: đặt trong Environment)
```

Khi khởi động, máy chủ ghi `Trợ lý AI: bật (...)` hoặc `Trợ lý AI: tắt, <lý do>`; khi tắt, trang ẩn hẳn khung trợ lý. Vì
trang có thể công khai: mỗi tin nhắn ≤ 1500 ký tự, ≤ 8 lần gọi mô hình và 1 lần xếp, mỗi cuộc ≤ 20 tin nhắn, cả máy chủ ≤ 30
tin nhắn mỗi giờ. Đổi bằng biến môi trường `AGENT_MODEL`, `AGENT_EFFORT`, `AGENT_TURNS_PER_HOUR`.

## Link công khai (Cloudflare Tunnel)

Solver cần ~20 luồng CPU trong 110 giây, nên máy chủ miễn phí (Render Free, Vercel) chạy chậm hoặc không chạy được. Cách đơn
giản nhất là chạy web trên máy mạnh của nhóm rồi mở ra ngoài bằng Cloudflare Tunnel, không cần tài khoản:

1. Cài một lần: `winget install --id Cloudflare.cloudflared` (mở PowerShell mới sau khi cài).
2. Cửa sổ 1: `python web/server.py --port 8000`
3. Cửa sổ 2: `cloudflared tunnel --no-autoupdate --url http://localhost:8000`
4. Trong log của cửa sổ 2 có dòng `https://<tên ngẫu nhiên>.trycloudflare.com`: đó là link công khai.

Link chỉ chạy khi máy bật (không ngủ) và cả hai cửa sổ còn chạy; chạy lại cloudflared thì link đổi. Muốn link cố định thì cần
tài khoản: ngrok (miễn phí, một tên miền cố định) hoặc Cloudflare với tên miền riêng.

Vì trang mở cho mọi người, máy chủ chỉ nhận đầu vào trong giới hạn của đề (vải ≤ 6000 × 1500 mm, ≤ 30 loại, ≤ 40 mảnh/bộ,
≤ 256 đỉnh, bán kính ≥ 1), chạy 1 lượt xếp và giữ tối đa 3 lượt chờ (người chờ thấy còn bao nhiêu lượt trước; lượt thứ 5 được
báo bận), nhớ 30 lần chạy gần nhất, và không gửi chi tiết lỗi ra trang (`MAX_WAITING`, `check_limits` trong `web/server.py`).

## Deploy Vercel

Ứng dụng cần Python server chạy nền để xử lý API, solver và luồng cập nhật trực tiếp; vì vậy Vercel chỉ phục vụ giao diện,
còn backend chạy trên Render.

1. Đẩy repository lên GitHub.
2. Trên Render, tạo **Blueprint** từ repository này và deploy cấu hình trong `render.yaml`. Quá trình build cài các thư viện
   cần thiết và tải bộ train công khai vào `dataset/`.
3. Trên Vercel, import cùng repository. `vercel.json` đã build giao diện và chuyển tiếp `/api/*` tới backend Render.
4. Chờ Render báo backend healthy, sau đó mở URL Vercel để kiểm tra.

Render Free có tài nguyên CPU hạn chế và có thể ngủ khi không hoạt động; lần gọi đầu có thể chậm và solver chạy chậm hơn máy
cá nhân.

Bước build trong `render.yaml` chạy `bash scripts/build_sparrow.sh`, nên backend có sparrow bản SIMD (nhanh hơn ~1,7 lần bản
thường) cùng các hằng số của v11. Trong một container Linux 4 CPU, bước này mất ~2 phút, và solver được 31 bộ ở `set_000000`
như máy Windows. Service tạo tay trên Render (không qua Blueprint) thì vào **Settings → Build Command**, đặt:

```
pip install -r web/requirements.txt && git clone --depth 1 https://github.com/miqua2308/ITHackathon.git dataset && bash scripts/build_sparrow.sh
```

rồi bấm **Manual Deploy → Deploy latest commit**. Thiếu sparrow (build lỗi) thì chế độ **Mạnh** dùng solver dự phòng.

## Kiểm tra trên trang demo (https://it-hackathon-2026.vercel.app/)

1. Mở file đầu vào (ví dụ `dataset/train/set_000000.json`) bằng Notepad, copy toàn bộ, **dán vào ô "JSON đầu vào"**.
   Đừng dùng nút "Mở tệp JSON": nút này đổi tên mảnh thành A, B, C… và trùng tên với bộ mẫu, khiến bước sau báo "Không tìm thấy mảnh".
2. Bấm **"Nạp bố trí"**, chọn file `*_site.json` tạo bằng `scripts/to_site.py`.
3. Xem số **"Vi phạm"**, rồi bấm **"Nộp"** để xem số bộ, vải thừa và trạng thái.

Điểm khác của trang demo so với đề (đã kiểm tra mã nguồn trang):\
\- Chỉ tự nhận ra góc xoay 0/90/180/270°; góc khác phải kèm trường `rotation` (độ, 0-<360), `x`, `y` (`to_site.py` đã thêm).\
\- Giới hạn tối đa **400 mảnh** trên tấm vải.\
\- Khi xuất, trang ghi `piece_id` dạng `A1`, `A2`… (tên loại + số thứ tự), khác với đề (`piece_id` = tên loại).

Đã đối chiếu: đáp án 29 bộ của `set_000000` được trang chấm **HỢP LỆ, 29 bộ, vải thừa 1.723.078,985 mm²**,
trùng khớp tuyệt đối với `nest/checker.py`.

## Cấu trúc

| File | Nội dung |
|---|---|
| `nest/geometry.py` | Đọc JSON, diện tích, phép xoay + dời, khớp cứng (rigid fit) như checker của BTC |
| `nest/checker.py` | Checker vector: bản sao cứng (ε = 1e-6), nằm trong vải, khe ≥ 1 mm, đủ bộ |
| `nest/blf.py` | Solver nền: nở mảnh 0,5 mm, chia dải 1 mm, xếp tham lam theo "biên phải" (frontier) |
| `nest/solve.py` | Lệnh giải 1 bộ bằng solver nền; luôn tự kiểm tra lại và bỏ bộ lỗi trước khi xuất |
| `nest/sparrow_bridge.py` | Chuyển đề sang định dạng sparrow (khe 1,02 mm, xoay tự do, mảnh được nằm sát mép vải), chạy/dừng tiến trình sparrow, đọc kết quả về float64; trượt "cửa sổ" 6000 mm dọc dải để giữ nhiều bộ đủ nhất |
| `nest/blocks.py` | Xếp theo khối: chọn cỡ khối, ghép khối bằng knapsack, trượt khối sát nhau / xoay 180° (`Lineups`), lắp khối thành đáp án |
| `scripts/build_sparrow.sh` | Build sparrow trên Linux/macOS (vd. bước build của Render): cài Rust nếu thiếu, tải sparrow, áp patch, build bản thường + SIMD |
| `scripts/tune_blocks.py` | So sánh cỡ khối / cách chia luồng bằng "số bộ lẻ" (`--inputs` để dùng đầu vào ngoài bộ train) |
| `scripts/stress_inputs.py`, `scripts/stress_run.py` | Tạo đầu vào lạ trong giới hạn của đề; chạy từng đầu vào như máy chấm (tiến trình mới, 2 phút, checker) |
| `scripts/tune_phaseb.py` | So sánh lịch pha 2: 1 lượt dài hay nhiều lượt ngắn nối tiếp, chạy tiếp từ khối tốt nhất hay chạy lại từ đầu |
| `scripts/tune_restart.py` | So sánh lịch pha 1: 1 lượt dài hay nhiều lượt ngắn (nhiều seed) |
| `scripts/tune_sparrow_cfg.py` | So sánh cài đặt của sparrow: chia thời gian khám phá/nén, đơn giản hoá hình, lấp khe hẹp |
| `scripts/tune_auto.py` | Dò ~30 hằng số của sparrow cùng lúc: mỗi lượt 5 cài đặt ngẫu nhiên trên cùng một khối (hoặc cùng một dải cho pha 2), rồi hồi quy tuyến tính ra tác dụng của từng giá trị kèm sai số; không gian `around` dò một bước quanh giá trị của v11 |
| `scripts/tune_squeeze.py` | So sánh cách nén cả dải ở pha 2: một lượt sparrow dùng hết luồng hay nhiều lượt song song (số vùng × số luồng), trên các dải n+1 bộ đã lưu |
| `nest/solve_sparrow.py` | `solve()` = v16 (mức sàn, chạy song song với pha 1 → pha 1 xếp các cỡ khối ~30 mảnh song song (nhiều hơn khi mảnh nhỏ so với khổ vải; ≥ 3 lượt kể cả máy ít luồng) → ghép sát nhau → pha 2 nén cả dải n+1 bộ ở nhiều vùng song song, hoặc dừng luôn nếu dải đó dài hơn tấm vải quá 4%, hay bỏ giữa chừng khi nén không kịp; 12 giây nén cuối theo đúng hình mảnh; với sparrow cũ hoặc trên 1200 mảnh thì như v8: nén riêng các khối cần cho n+1 bộ, lượt ~20 s); `solve_strip()` = v5: mức sàn bằng solver nền → pha 1 dò các số bộ có cửa (≤ 84% trần) song song → pha 2 mọi lượt đua vào số bộ kế tiếp: lượt "tiếp" (từ dải n+1 ngắn nhất) và lượt "nối" (từ n bộ + 1 bộ). Thiếu sparrow hoặc sparrow lỗi: `fallback()` chạy Model 2 tới hạn, rồi solver nền |
| `scripts/tune_sparrow.py` | So sánh cách chia luồng / kiểu khởi đầu bằng độ dài dải cho n+1 bộ |
| `patches/sparrow-target-width.patch` | Phần sửa trong sparrow: `--target-width` (dừng sớm khi dải vừa tấm vải), `--windows` (nén dải dài ở nhiều vùng song song), `--expl-patience` và `--tune` (hằng số của sparrow, solver dùng từ v10/v11); `--samples`, `--expl-step`, `--simpl-tolerance`, `--concavity-cutoff`, `--shrink-range`, `--patience` để đo |
| `nest/render.py` | Vẽ SVG (trục y hướng lên như đề) |
| `scripts/bench.py`, `scripts/bench_sparrow.py` | Đo n, tỉ lệ dùng vải, thời gian trên nhiều bộ train |
| `nest/site_format.py`, `scripts/to_site.py` | Chuyển đáp án sang file nạp được trên trang demo |
| `web/server.py`, `web/static/` | Web demo: chọn bộ rập, xếp, xem sơ đồ, so sánh, chấm và tải đáp án |
| `web/agent.py` | Trợ lý AI trên Claude API: hỏi đáp tiếng Việt, gọi công cụ đọc bộ rập và chạy bộ giải v16 |
| `note/engine.py` | Máy xếp theo NOTE (numba): dải 1 mm, Bottom-Left / Bottom-Left-Fill, vị trí ứng viên theo lưới Y 2 mm, chấm điểm Bottom-Left, Best-Fit, mép phải hoặc bằng cây XGBoost |
| `note/solver.py` | Model 1 (Bottom-Left), Model 2 (multi-start 10 chiến lược + SA/local search trên thứ tự và góc xoay), Model 3 (Model 2 + ML); `python -m note.solver` chạy Model 2, là solver dự phòng khi thiếu sparrow |
| `note/ml.py`, `note/models/*.json` | Giai đoạn 3: tạo dữ liệu, huấn luyện XGBoost chấm vị trí ứng viên và chọn chiến lược theo đặc trưng bộ đề |
| `scripts/ablation.py` | Chạy 3 model trên 20 bộ đo, kiểm tra bằng checker, in tổng n, vải thừa, % dùng vải, thời gian, số đáp án hợp lệ |

## Kết quả

### Solver nền

20 bộ train, 30 giây/bộ:

| Phiên bản | Tỉ lệ dùng vải TB | Tổng n | Hợp lệ |
|---|---|---|---|
| Baseline, 4 góc (0/90/180/270°) | **71,5%** | 342 | 20/20 |
| Baseline, 8 góc | 71,0% | 339 | 20/20 |
| Baseline, 16 góc | 66,1% | 306 | 20/20 |

### Solver mạnh: từ v1 tới v16

20 bộ train như trên, máy 16 nhân / 22 luồng:

| Phiên bản | Thời gian/bộ | Tỉ lệ dùng vải TB | Tổng n | Hợp lệ |
|---|---|---|---|---|
| Solver nền, 4 góc | 30 s | 71,5% | 342 | 20/20 |
| sparrow v1: thử 4 số bộ song song, 2 bộ đề chạy cùng lúc | 90 s | 75,8% | 363 | 20/20 |
| sparrow v4: mức sàn + "đua" + dừng sớm khi vừa vải | ≤ 108 s | 76,8% | 369 | 20/20 |
| sparrow v5: v4 + lượt "nối" + bỏ số bộ vô vọng | ≤ 108 s | 77,3% | 370 | 20/20 |
| sparrow v6: xếp theo khối + ghép bằng knapsack | ≤ 108 s | 81,4% | 390 | 20/20 |
| sparrow v7: v6 với khối ~30 mảnh, pha 2 thử thêm khối lớn | ≤ 108 s | 81,4% | 390 | 20/20 |
| sparrow v8: pha 2 nhắm thẳng n+1 bộ + trượt các khối sát vào nhau | ≤ 108 s | 81,9% | 393 | 20/20 |
| sparrow v9: pha 2 nén cả dải n+1 bộ ở nhiều vùng song song | ≤ 106 s | 82,8% | 397 | 20/20 |
| sparrow v11: v9 + bản SIMD + hằng số của sparrow chỉnh lại | ≤ 105 s | 82,8% | 397 | 20/20 |
| sparrow v12: v11 + dừng sớm khi không thể thêm bộ | TB 91 s, ≤ 105 s | 83,6% | 400\* | 20/20 |
| sparrow v13: v12 + bỏ nén giữa chừng khi không kịp | TB 81 s, ≤ 96 s | 83,1% | 398\* | 20/20 |
| sparrow v14: v13, luật dừng sớm chịu được dải nén nhanh | TB ~83 s, ≤ 105 s (tính từ v12 chạy lại) | 83,3% | 398\*\* | - |
| sparrow v15: v14 + sát mép vải, dừng khi vừa thật, 12 giây cuối theo đúng hình mảnh | TB 82 s, ≤ 106 s | 83,3% | 399\* | 20/20 |
| **sparrow v16: v15, xét bỏ nén từ giây 6 thay vì 12** | TB 82 s, ≤ 105 s | **83,7%** | **401**\* | 20/20 |

\*, \*\*: xem chú thích ở bảng **Các bước tăng chính**.

v6 không kém v5 ở bộ nào, hơn ở 17/20 bộ (`set_000250` +3, `set_000600` +2). So với solver nền: +48 bộ trên 20 bộ đề.

v7 cho kết quả trùng v6 ở cả 20 bộ (lợi ~1% về mm/bộ khi tinh chỉnh chưa đủ để thêm trọn 1 bộ); giữ v7 vì đa dạng hơn.

#### v15: sát mép vải và hình mảnh chính xác

Ba thay đổi nhỏ, đều lấy lại vài mm mà sparrow để phí:

\- **Sát mép vải.** Xem toạ độ mảnh trong đáp án thì thấy sparrow giữ khe 1,02 mm với cả bốn "tường" của dải, kể cả mép trên
và mép dưới tấm vải, trong khi đề không cần khe ở mép vải. Mỗi tấm vải mất ~2 mm bề rộng (0,14%). Giờ dải đưa cho sparrow cao
hơn 1,01 mm ở mỗi mép (`EDGE_ROOM` trong `nest/sparrow_bridge.py`), rồi dời mảnh về lại: các mảnh nằm từ y = 0,03 tới 1499,98 mm.\
\- **Dừng khi dải vừa thật.** Độ dài dải sparrow báo cũng có khe 1,02 mm ở hai đầu, nên dải "dài 6002 mm" vẫn vừa tấm vải.
Trước đây pha 2 đòi ≤ 5999,95 mm mới dừng, nên có khi nén tiếp vô ích; giờ dừng ở ≤ 6001,97 mm (log vẫn ghi theo độ dài của
sparrow, nên "còn dư 1,0 mm" vẫn có thể là vừa).\
\- **12 giây cuối theo đúng hình mảnh.** Mặc định sparrow làm hình mảnh to ra một chút (tới 0,1%) để tính nhanh hơn. Giờ pha 2 chạy
hai lượt nối nhau: lượt đầu như cũ, rồi 12 giây cuối chạy tiếp từ dải của lượt đầu với `--simpl-tolerance 0` (`EXACT_SECONDS`
trong `nest/solve_sparrow.py`). Thử trên 12 dải train, mỗi dải 2 lần: 24 + 12 giây cho dải ngắn hơn **5,3 ± 1,2 mm** so với 36
giây hình làm to (ngắn hơn ở 17/20 lần); dùng hình chính xác từ đầu chỉ ngắn hơn 2,2 ± 1,8 mm, vì tính chậm hơn nên tìm được ít.

| 40 bộ train | v12 | v12 chạy lại | v13 | v15 |
|---|---|---|---|---|
| Tổng số bộ | 811 | 809 | 809 | **810** |
| 20 bộ đo chính | 400 | 398 | 398 | 399 |
| Thời gian trung bình | 89,4 giây | 90,7 giây | 81,2 giây | **81,0 giây** |
| Lâu nhất | 105,0 giây | 105,1 giây | 103,6 giây | 105,5 giây |

So với v13 (`out/v15_40`): hơn ở `set_000125` (24 bộ; khối 1 bộ ngắn hơn ~3 mm nhờ sát mép nên pha 1 ghép được 24 khối, mọi lần
chạy trước đều 23) và `set_000250` (37, nén thành công); kém ở `set_000075` và `set_000800`, nơi pha 1 ra khối dài hơn nên dải n+1
dư nhiều hơn. Hơn 1 bộ vẫn nằm trong mức may rủi, nhưng phần lấy lại ở mép là chắc chắn. 10 lần nén thêm được bộ (v13: 9). Trong
4 lần nén chạy tới đoạn hình chính xác, 1 lần thành công (`set_000775`, ở giây 31).

18 đầu vào lạ (`out/stress/v15`): đều hợp lệ, lâu nhất 109,2 giây (`v256_negative`). So với v11: `small_set_7500` 3317 → **3354**
bộ, `one_circle_7000` 5158 → **5173**, `statement_example` 441 → **442** (mảnh nhỏ thì 2 mm bề rộng cũng đủ thêm mảnh);
`scale060_000000` 87 → 86 (lần này nén dải 87 bộ không kịp, còn dư 10 mm). Các đầu vào khác bằng v11, và 7 đầu vào xong sớm hơn
12-36 giây nhờ các luật dừng sớm của v12-v14.

**Đã thử sau v15: đúng hình mảnh ở pha 1.** Trên 16 bộ train chưa dùng để đo, 5 cỡ khối chạy song song như pha 1: xếp 55 giây,
rồi chạy tiếp 12 giây theo hình làm to (BS) hoặc theo đúng hình mảnh (BE), so với một lượt 67 giây liền như solver đang làm (C).
BE hơn BS **0,008 ± 0,004 bộ lẻ** mỗi bộ đề (khối ngắn hơn 0,056%, hơn ở 13/16 bộ đề), nhỏ hơn 0,01 bộ. Nhưng chạy tiếp 12 giây
sau khi dừng chỉ thêm 0,004 bộ lẻ, trong khi C hơn lượt 55 giây ~0,06 (± 0,05: hai lượt độc lập nên lệch nhiều). Vậy chia lượt xếp
khối làm hai mất nhiều hơn phần được, nên pha 1 vẫn một lượt dài với hình làm to. Có thể vì mép khối vốn đã được trượt sát
theo hình chính xác khi ghép, nên phần mảnh to ra ở pha 1 ít ảnh hưởng hơn ở pha 2.

#### v13 và v14: bỏ nén giữa chừng

v12 chỉ bỏ pha 2 khi dải n+1 bộ dư quá 240 mm ngay từ đầu. Dải dư ít hơn thì vẫn được nén đủ ~36 giây, dù phần lớn các lần
nén đó không thêm được bộ nào. v13 đọc log của sparrow mỗi giây trong lúc nén (`SparrowJob.progress()` trong
`nest/sparrow_bridge.py`). Từ giây thứ 12, nếu dải còn dư hơn **3 mm cho mỗi giây còn lại** (cộng 3 giây của vòng gộp đang
chạy), solver bỏ luôn (`GIVE_UP_*` trong `nest/solve_sparrow.py`).

Ngưỡng lấy từ 123 lần nén có ghi độ dài dải theo thời gian: 92 lần trên 46 dải train, và 31 lần trên 40 bộ đo. Sau giây thứ 12,
không lần nào nén bớt được quá 1,23 mm cho mỗi giây còn lại (lần thành công chậm nhất cũng chỉ cần 1,13 mm), nên ngưỡng 3 mm có
biên an toàn hơn gấp đôi.

Cách đo: chạy lại v12 trên 40 bộ train, cho luật chỉ ghi lại chứ không dừng (`--set GIVE_UP_RATE=1e9`, `out/v12b_40`). Như vậy
biết chắc luật sẽ bỏ lần nén nào và lần đó có thêm được bộ hay không:

| 40 bộ train | v12 | v12 chạy lại | v13 (theo lần chạy lại) |
|---|---|---|---|
| Tổng số bộ | 811 | 809 | 809: không lần nén nào bị bỏ nhầm |
| Bộ đề bỏ nén giữa chừng | 0 | 0 | 21/40 |
| Thời gian trung bình | 89,4 giây | 90,7 giây | **~82 giây** (bớt 8,8 giây) |

Một lần chạy thật với ngưỡng 2,5 mm (`out/v13_40`) được 809 bộ, trung bình 81,2 giây. Lần đó kém lần chạy v12 đầu ở
`set_000450` và `set_000500`; nhưng v12 chạy lại cũng kém đúng `set_000450` (và `set_000200`), nên chênh ~2 bộ trên 40 bộ là may
rủi của pha 1. Ngưỡng cuối vẫn được nâng lên 3 mm cho chắc. Khi so các cài đặt bằng "số bộ lẻ" thì tắt cả hai cách dừng sớm
(`--set HOPELESS_SHARE=1e9 GIVE_UP_RATE=1e9`).

**v14.** Hai luật trên mới chỉ được đo trên bộ train. Chạy lại 11 đầu vào lạ có pha 2, tắt cả hai luật và ghi tiến độ nén
(`out/stress/v13_free`), thấy hai chỗ có thể bỏ nhầm:

\- `v256_negative`: dải dư 155 mm nén thành công (33 bộ) với tốc độ ~5 mm/giây, gấp 4 lần mức nhanh nhất trên bộ train. Ở
giây 12 dải còn dư 82 mm, nên v13 sẽ bỏ.\
\- `thin_slivers`: khối của sparrow xếp lỏng (solver nền hơn mọi cách ghép khối), nên dải nén bớt ~7600 mm trong 34 giây,
trong khi luật của v12 bỏ mọi dải dư quá 240 mm.

v14 sửa cả hai:

\- Chỉ bỏ nén giữa chừng khi dải còn dư hơn (số giây còn lại + 3) × max(3 mm/giây, 2 × tốc độ nén 6 giây gần nhất), và không
bỏ trong 6 giây cuối (`GIVE_UP_PACE`, `GIVE_UP_WINDOW`). Trên 117 lần nén đã ghi (bộ train, 40 bộ đo, đầu vào lạ), mọi lần
thành công đều còn ít nhất 2,3 lần khoảng cần. Trên 40 bộ đo (theo `out/v12b_40`), v14 vẫn bớt 8,1 giây/bộ (v13: 8,8) mà không
bỏ nhầm lần nào.\
\- Luật dừng ngay từ đầu của v12 không áp dụng khi kết quả tốt nhất là của solver nền (không có ở bộ train nào).

Chạy thử 5 đầu vào lạ (`out/stress/v14_try`): tất cả hợp lệ. `big_pieces` và `thin_slivers` nén 13-15 giây rồi bỏ.
`max40_types30` bỏ ở giây 25 khi còn dư 38 mm và chỉ còn 9 giây, nén chậm hơn 1,5 mm/giây (lần chạy trước của đầu vào này, ở
giây 25 chỉ còn dư 2,5 mm và thành công). `v256_negative` lần này nén không kịp (còn dư 37 mm) nhưng không bị bỏ giữa chừng.

**v16.** Xét bỏ nén từ giây 6 thay vì giây 12 (`GIVE_UP_AFTER`). Tính lại trên 117 lần nén đã ghi: không lần thành công nào bị
bỏ, và 40 bộ đo nhanh hơn ~0,7 giây/bộ (từ giây 4 thì sẽ bỏ nhầm `v256_negative`). Lần chạy thử đầu tiên cho thấy một lỗi:
`v256_negative` (mảnh 256 đỉnh) ghi độ dài dải đầu tiên ở giây 1-2, nên tới giây 6 chưa đủ 6 giây để đo tốc độ nén, và luật
coi tốc độ là 0 rồi bỏ khi còn dư 110 mm. Giờ luật chỉ bỏ khi đã đo được tốc độ nén qua đủ 6 giây. Tính lại với các điểm đo lệch
sớm 1 giây tới trễ 4 giây: vẫn không bỏ nhầm lần nào. Chạy thử (`out/v16_try`, `out/v16_try2`, `out/stress/v16_try*`): 4 bộ
train và 3 đầu vào lạ đều hợp lệ, số bộ như v15; `set_000125` và `set_000575` bỏ ở giây 6 thay vì 12, `v256_negative` được nén
tới cuối (109,3 giây).

Chạy đủ 40 bộ train (`out/v16_40`):

| 40 bộ train | v15 | v16 |
|---|---|---|
| Tổng số bộ | 810 | **812** |
| 20 bộ đo chính | 399 (83,3% vải) | **401** (83,7% vải) |
| Thời gian trung bình | 81,0 giây | **80,6 giây** |
| Lâu nhất | 105,5 giây | 104,5 giây |
| Hợp lệ | 40/40 | 40/40 |
| Lần nén thêm được bộ | 10 | 13 |
| Lần nén bỏ giữa chừng | 23, sớm nhất ở giây 12 | 22, sớm nhất ở giây 6 |

Hơn v15 1 bộ ở `set_000075`, `set_000300`, `set_000450`, kém 1 bộ ở `set_000625`. Luật mới chỉ cho bỏ nén sớm hơn chứ không xếp
dày hơn, nên 2 bộ hơn là may rủi của pha 1. Thời gian trung bình giảm 0,4 giây/bộ đề, cũng nhỏ so với chênh lệch giữa các lần chạy.

#### v12: dừng sớm

Điểm là diện tích vải thừa, nên chỉ số bộ n quyết định; hai đội bằng điểm thì đội chạy nhanh hơn thắng. Ở pha 2, solver lấy
dải ngắn nhất cho n+1 bộ và nén nó ~36 giây. Trong 320 lần nén như vậy (log của v9-v11 trên bộ train), lần thêm được bộ có dải
dư nhiều nhất lúc bắt đầu chỉ là 120 mm, và chưa lần nào nén bớt quá 165 mm trong 36 giây. Vậy với dải dư 200-500 mm, 36 giây đó
không bao giờ thêm được bộ nào.

v12 dừng ngay nếu dải cho n+1 bộ dài hơn tấm vải quá **4% (240 mm)**, cả khi vừa thêm được 1 bộ và đang nhắm bộ tiếp theo
(`HOPELESS_SHARE` trong `nest/solve_sparrow.py`). Pha 1 không đổi, nên số bộ không đổi. Chạy v12 trên 40 bộ train (`out/v12_40`):

| | v11 | v12 |
|---|---|---|
| Tổng số bộ (40 bộ đề) | 809 | 811 (hơn 4, kém 2 bộ đề: may rủi của pha 1) |
| Bộ đề dừng sớm | 0 | 19/40, xong lúc 68-94 giây (TB 73) |
| Thời gian trung bình | 104,1 giây | **89,4 giây** |
| Lâu nhất | 104,6 giây | 105,0 giây |
| Hợp lệ | 40/40 | 40/40 |

Ở 19 bộ đề dừng sớm, v12 được 303 bộ, v11 được 299. Khi so các cài đặt bằng "số bộ lẻ" thì nên tắt dừng sớm
(`bench_sparrow.py --set HOPELESS_SHARE=1e9`), vì phần nén ở pha 2 cũng làm số bộ lẻ tăng dù không thêm bộ nguyên.

#### v10 và v11: sparrow nhanh hơn và các hằng số chỉnh lại

Hai bản này giữ nguyên cách làm của v9, chỉ cho sparrow chạy tốt hơn trong ~1 phút mỗi lượt:

\- **v10**: dùng bản sparrow SIMD (thử được nhiều hơn 60-90% mỗi giây), và cho sparrow bỏ một độ dài sớm hơn khi chưa xếp vừa
(`--expl-patience 1 50`). Mặc định 3 lần × 200 vòng hợp với lượt chạy 20 phút; trong ~60 giây nó chỉ bỏ được một lần, tức gần
như không đảo bố cục để tìm cách xếp khác. Với mảnh nhỏ hơn mọi bộ train (vuông + tam giác 40 mm) thì cài đặt mới kém hơn
(3170 và 3317 bộ so với 3268 và 3325), nên solver giữ mặc định ở đó.\
\- **v11**: chỉnh lại các hằng số bên trong sparrow. `scripts/tune_auto.py` dò ~30 hằng số cùng lúc: mỗi lượt lấy ngẫu nhiên một
bộ train (không phải 40 bộ đo) và một cỡ khối, chạy 5 cài đặt ngẫu nhiên song song 55 giây như pha 1, rồi hồi quy tuyến tính
ra tác dụng của từng giá trị kèm sai số. 1300 lượt dò rộng, 1300 lượt dò quanh các giá trị tốt, rồi so trực tiếp bộ ghép với
v10 trong 490 lượt: khối **ngắn hơn 0,45% ± 0,09%**. Pha 2 dò riêng (200 lượt nén cả dải, 16 dải): `eps` 0,005 nén thêm
6,6 ± 2,0 mm trong 36 giây (thường nén được 30-100 mm).

Giá trị v11 dùng (`BLOCK_OPTIONS` và `WHOLE_OPTIONS` trong `nest/solve_sparrow.py`):

| Hằng số | sparrow | v11 | Ý nghĩa |
|---|---|---|---|
| `eps` | 0,01 | 0,007 (pha 2: 0,005) | độ "mềm" khi đo độ chồng lấn, theo đường kính mảnh |
| `expl_step` | 0,001 | 0,004 | rút độ dài bao nhiêu sau mỗi lần xếp vừa |
| `c_strikes`, `c_iters` | 5, 100 | 1, 50 | độ kiên nhẫn ở giai đoạn nén cuối |
| `cont` | 50 | 20 | số vị trí thử ngẫu nhiên trên cả dải mỗi lần dời mảnh |
| `snd_t0` | 0,01 | 0,005 | bước dịch đầu tiên khi tinh chỉnh vị trí |
| `poles1-3` | 64, 16, 8 | 32, 10, 5 | số hình tròn xấp xỉ mỗi mảnh khi kiểm va chạm |
| `gls_min` | 1,2 | 1,1 | trọng số phạt va chạm tăng chậm nhất bao nhiêu |

Từng giá trị riêng lẻ chỉ lợi rất ít: vài giá trị trông tốt ở lượt dò đầu (`eps`, `poles`: −0,25%) thì ở lượt dò sau chỉ còn
~0%. Vì vậy chỉ giữ bộ ghép đã được so trực tiếp. Đã thử và bỏ: lật ngược mảnh lớn 180° khi đảo bố cục, và đổi chỗ hai mảnh
lớn khi nén cả dải (dài thêm 8-30 mm). Phạt va chạm mạnh hơn (`gls_max` 3) hay `eps` 0,02 thì kém rõ.

**Đo cả solver** trên 20 bộ chưa dùng để chỉnh (`set_000025` … `set_000975`) và 20 bộ đo chính, chạy xen kẽ v10 và v11 trên
từng bộ, 110 giây mỗi bộ:

| Bộ đề | v10 | v11 | Bộ lẻ v10 | Bộ lẻ v11 |
|---|---|---|---|---|
| `set_000025` | 14 | 14 | 14,60 | 14,72 |
| `set_000075` | 29 | 29 | 29,22 | 29,25 |
| `set_000125` | 23 | 23 | 23,90 | 23,92 |
| `set_000175` | 16 | 16 | 16,40 | 16,43 |
| `set_000225` | 9 | 9 | 9,47 | 9,65 |
| `set_000275` | 14 | 14 | 14,39 | 14,38 |
| `set_000325` | 20 | 20 | 20,48 | 20,42 |
| `set_000375` | 27 | 27 | 27,30 | 27,14 |
| `set_000425` | 23 | 23 | 23,48 | 23,33 |
| `set_000475` | 32 | 32 | 32,87 | 32,97 |
| `set_000525` | 13 | 13 | 13,50 | 13,53 |
| `set_000575` | 30 | **31** | 30,57 | 31,18 |
| `set_000625` | 24 | 24 | 24,35 | 24,55 |
| `set_000675` | 26 | 26 | 26,28 | 26,30 |
| `set_000725` | 33 | **34** | 33,68 | 34,09 |
| `set_000775` | 18 | 18 | 18,08 | 18,21 |
| `set_000825` | 13 | 13 | 13,03 | 13,07 |
| `set_000875` | 16 | 16 | 16,85 | 16,82 |
| `set_000925` | 18 | 18 | 18,23 | 18,15 |
| `set_000975` | 12 | 12 | 12,31 | 12,50 |
| **Tổng** | **410** | **412** | 418,98 | 420,61 |

| Bộ đề | v10 | v11 | Bộ lẻ v10 | Bộ lẻ v11 |
|---|---|---|---|---|
| `set_000000` | 31 | 31 | 31,28 | 31,50 |
| `set_000050` | 20 | 20 | 20,16 | 20,11 |
| `set_000100` | 17 | 17 | 17,84 | 17,87 |
| `set_000150` | 9 | 9 | 9,46 | 9,35 |
| `set_000200` | **21** | 20 | 21,15 | 20,88 |
| `set_000250` | 36 | 36 | 36,91 | 36,85 |
| `set_000300` | 18 | 18 | 18,80 | 18,93 |
| `set_000350` | 10 | 10 | 10,09 | 10,13 |
| `set_000400` | 32 | 32 | 32,35 | 32,16 |
| `set_000450` | 29 | 29 | 29,85 | 29,98 |
| `set_000500` | 10 | 10 | 10,81 | 10,90 |
| `set_000550` | 10 | 10 | 10,38 | 10,53 |
| `set_000600` | 32 | 32 | 32,55 | 32,74 |
| `set_000650` | 16 | 16 | 16,37 | 16,87 |
| `set_000700` | 28 | **29** | 28,91 | 29,28 |
| `set_000750` | 9 | 9 | 9,25 | 9,44 |
| `set_000800` | 14 | 14 | 14,62 | 14,81 |
| `set_000850` | 14 | 14 | 14,82 | 14,88 |
| `set_000900` | 17 | 17 | 17,57 | 17,52 |
| `set_000950` | 24 | 24 | 24,23 | 24,35 |
| **Tổng** | **397** | **397** | 407,40 | 409,07 |

Cả 40 bộ: **809 bộ so với 807**, "bộ lẻ" +0,46% ± 0,14% (hơn ở 28/40), 40/40 hợp lệ, lâu nhất 104,6 giây (v10 104,8). Riêng
v10 so với v9 (chạy xen kẽ trên 20 bộ chưa dùng để chỉnh): 409 so với 407 bộ, bộ lẻ +0,49% ± 0,20%.

18 đầu vào lạ: đều hợp lệ, lâu nhất 106,8 giây; v11 hơn v10 ở `pants_circles` 27 → 28, `scale040_000250` 215 → 217,
`scale050_000150` 35 → 36, `scale060_000000` 85 → 87, `statement_example` 440 → 441, kém ở `one_circle_7000` 5163 → 5158.
`small_set_7500` 3213 → 3317 là may rủi: mảnh ở đó nhỏ hơn mọi bộ train nên cả hai bản đều dùng mặc định của sparrow.
6 luồng (20 bộ đo chính): 398 bộ, lâu nhất 104,2 giây.

#### Đã thử sau v11

Không có gì tốt hơn v11, nên solver giữ nguyên:

\- **Dò quanh các hằng số của v11** (`tune_auto.py --space around`, 1300 lượt): không giá trị nào lợi rõ. Tốt nhất là `gls_max`
1,75 (khối ngắn hơn 0,14% ± 0,05%), nhưng trong 24 giá trị thì một giá trị như vậy dễ là may rủi. Các hằng số coi như đã chỉnh hết.\
\- **Cỡ khối** (`tune_blocks.py`, 30 bộ train chưa dùng, 67 giây như pha 1, cài đặt của v11): khối ~30 mảnh vẫn tốt nhất; ~40
mảnh −0,07% ± 0,08% bộ lẻ (hơn 16, kém 14 bộ đề), ~55 mảnh −0,14% ± 0,09% (hơn 13, kém 17).\
\- **Nén cả dải ở pha 2** (`tune_squeeze.py`, 240 lượt trên 16 dải đã lưu, 36 giây): một lượt sparrow với 5 vùng × 4 luồng nén
được trung bình 66 mm. Hai lượt 5 vùng × 2 luồng, một lượt 10 vùng × 2 luồng, hai lượt 10 vùng × 1 luồng hay bốn lượt 5 vùng
× 1 luồng đều nén ít hơn, từ 0,7 mm (trong mức may rủi) tới 7,6 mm, nên giữ một lượt. Cho nén tới 90 giây cũng chỉ thêm 2-9 mm
so với 36 giây.\
\- **Mảnh dài, hẹp**: với đầu vào lạ `thin_slivers`, khối chỉ xếp được 29 bộ nên v11 lấy 66 bộ của solver nền. Xếp cả dải
(`solve_strip`) được 74 bộ mà mới dùng 4685 mm vải, nhưng mỗi bước chỉ thêm 1 bộ nên trong 2 phút không đi xa hơn. Với `scale150`
và `scale250` (mảnh to gấp 1,5 và 2,5 lần) thì xếp cả dải không hơn xếp theo khối. Mảnh dài nhất của mỗi bộ train chỉ 332-577
mm, dài nhất gấp 28 lần bề ngang, nên chưa làm cách riêng cho kiểu mảnh này.

#### v9: nén cả tấm vải một lúc

v8 nén từng khối riêng rồi ghép lại, nên các mảnh ở hai bên mối nối không bao giờ được xếp lại cùng nhau. v9 ghép các khối thành
dải n+1 bộ ngắn nhất (dài hơn tấm vải tới ~10%), rồi đưa **cả dải** cho sparrow nén tiếp.

sparrow gốc nén dải dài rất chậm: mỗi bước nó cắt dải ở một chỗ ngẫu nhiên, đẩy phần bên phải sang trái một chút rồi gỡ va chạm
quanh chỗ cắt. Vì chỉ các mảnh gần chỗ cắt phải xếp lại, có thể làm nhiều chỗ cùng lúc. Phần đội viết thêm trong sparrow
(`windows.rs`):

\- Chia dải thành 5 vùng (máy 22 luồng), mỗi vùng 4 luồng. Mỗi vùng chỉ được dời mảnh của mình và chỉ xét va chạm với mảnh ở gần.\
\- Mỗi 3 giây, cộng phần rút ngắn của mọi vùng vào một dải chung, gỡ va chạm ở ranh giới, rồi chia lại vùng ở chỗ khác.\
\- Bước nén tự chỉnh: thành công thì bước dài hơn, thất bại thì ngắn đi. Bước mặc định của sparrow (3 mm trên dải 6000 mm) quá to.\
\- Dừng ngay khi dải vừa tấm vải, rồi thử tiếp n+2 bộ nếu còn giờ.

Lịch: 65% thời gian cho pha 1 (xếp khối), 35% cho pha 2 (nén cả dải).

**Đo trên 20 bộ chưa từng dùng để chỉnh** (`set_000025`, `set_000075`, … `set_000975`), chạy xen kẽ v8 và v9 trên từng bộ để nhiệt
độ máy ảnh hưởng đều. "Bộ lẻ" tính cả phần của bộ kế tiếp đã vừa chỗ:

| Bộ đề | v8 | v9 | Bộ lẻ v8 | Bộ lẻ v9 |
|---|---|---|---|---|
| `set_000025` | 14 | 14 | 14,47 | 14,72 |
| `set_000075` | 28 | 28 | 28,37 | 28,70 |
| `set_000125` | 23 | 23 | 23,56 | 23,66 |
| `set_000175` | 16 | 16 | 16,07 | 16,16 |
| `set_000225` | 9 | 9 | 9,46 | 9,51 |
| `set_000275` | 14 | 14 | 14,07 | 14,26 |
| `set_000325` | 20 | 20 | 20,22 | 20,34 |
| `set_000375` | 26 | **27** | 26,62 | 27,01 |
| `set_000425` | 22 | **23** | 22,99 | 23,15 |
| `set_000475` | 32 | 32 | 32,43 | 32,78 |
| `set_000525` | 13 | 13 | 13,28 | 13,62 |
| `set_000575` | 30 | 30 | 30,46 | 30,64 |
| `set_000625` | 23 | 23 | 23,43 | 23,67 |
| `set_000675` | 25 | **26** | 25,85 | 26,28 |
| `set_000725` | 33 | 33 | 33,40 | 33,51 |
| `set_000775` | 17 | 17 | 17,71 | 17,91 |
| `set_000825` | 12 | 12 | 12,63 | 12,81 |
| `set_000875` | 16 | 16 | 16,45 | 16,58 |
| `set_000925` | 18 | 18 | 18,04 | 18,14 |
| `set_000975` | 12 | 12 | 12,32 | 12,41 |
| **Tổng** | **403** | **406** | 411,83 | 415,84 |

v9 hơn ở 3 bộ đề, không kém ở bộ nào; số bộ lẻ cao hơn ở cả 20 bộ (trung bình +0,2 bộ mỗi bộ đề). Lâu nhất 104,9 giây, v8
108,2 giây. Chỉ 3/20 bộ đề thêm được trọn 1 bộ, vì +0,2 bộ thường chưa đủ lấp phần còn thiếu.

**Trên 20 bộ đo chính** (đã dùng để chỉnh v1-v9, nên phép đo ở trên đáng tin hơn): v9 được **397 bộ**, 406,00 bộ lẻ; v8 chạy
lại được 394 bộ, 403,26 bộ lẻ. So với lần đo v8 trong bảng **Từng bộ đề** (393), v9 hơn ở 4 bộ đề, không kém ở bộ nào. So với
lần chạy lại, v9 hơn ở 4 bộ đề và kém ở 1 (`set_000450`: 30 → 29). Lâu nhất 105,1 giây.

Các cách chia thời gian khác (pha 1 chiếm 25%, 45%, 65%; có hoặc không nén riêng từng khối ở giữa) chênh nhau không quá mức may
rủi trên 8 bộ đề, nên giữ lịch đơn giản nhất. Thêm bước đổi chỗ hai mảnh khi bí, hoặc thử lâu hơn khi bí, cũng không giúp.

Khi tổng số mảnh có thể vượt 1200 (mảnh nhỏ) thì mỗi bước nén cả dải quá chậm, nên solver dùng pha 2 của v8.

#### v8

v8 hơn v7 ở 3 bộ (`set_000400` 31 → 32, `set_000600` 31 → 32, `set_000950` 23 → 24), không kém ở bộ nào. Hai thay đổi:

\- **Trượt khối sát nhau.** Trước đây các khối đứng cạnh nhau như hộp chữ nhật, cách nhau 1,02 mm từ "tường" tới "tường".
Nhưng mép các mảnh không phẳng, nên khối sau còn trượt sang trái được vài mm cho tới khi các *mảnh* (không phải
tường) cách nhau 1,02 mm; một khối cũng có thể xoay 180° nếu mép khớp hơn. Mỗi đường nối lấy lại ~2-5 mm, cả tấm
10-58 mm (`blocks.Lineups`: so mép hai khối theo từng dải ngang 0,25 mm, rồi quy hoạch động chọn dãy khối + hướng).\
\- **Pha 2 nhắm thẳng n+1 bộ.** Sau pha 1, tính dãy khối ngắn nhất chứa n+1 bộ và nó dư bao nhiêu mm so với tấm vải;
mọi luồng nén đúng các cỡ khối trong dãy đó, mỗi lượt ~20 giây (khởi đầu từ khối tốt nhất, seed mới, có đích độ
dài). Hết mỗi lượt thì tính lại dãy và đích. v8 cũng bỏ lượt "nối" cả tấm (bỏ đi không làm giảm bộ nào) và không để trống
luồng ở pha 1 khi bộ có ít cỡ khối.

Lịch pha 2 (`scripts/tune_phaseb.py`, 3 bộ, 50 giây, 5 luồng, khởi đầu từ cùng một khối): 1 lượt 50 s nén được 1,80%,
3 lượt 16 s 1,88%, 5 lượt 10 s 1,37%. Cùng một cỡ khối, chỉ đổi seed mà độ dài đã chênh ~3%, nên v8 chia lượt ~20 s để
mỗi lượt sau bắt đầu từ khối tốt nhất.

#### Vì sao xếp theo khối tốt hơn

Mọi bộ giống hệt nhau, nên thay vì bắt sparrow xếp một lúc 300-400 mảnh, ta xếp
khối m bộ (~60 mảnh) thật chặt rồi lặp lại dọc tấm vải. Với cùng thời gian, sparrow hội tụ tốt hơn hẳn trên bài nhỏ
(vd. `set_000000`: khối 3 bộ đạt mật độ 85,7% sau 40 giây, cả tấm chỉ ~81% sau 100 giây); đường ranh thẳng giữa các
khối gần như không tốn gì. Các khối cỡ khác nhau được ghép bằng bài toán cái túi không giới hạn (quy hoạch động theo số bộ, tính đúng tới mm lẻ).

#### Từng bộ đề

Số bộ của từng bộ đề qua các phiên bản:

| Bộ đề | Trần diện tích | Solver nền | v1 | v5 | v6 | v8 | v9 | % dùng vải (v9) |
|---|---|---|---|---|---|---|---|---|
| `set_000000` | 35,9 | 27 | 29 | 29 | 30 | 30 | **31** | 86,4% |
| `set_000050` | 23,6 | 17 | 18 | 18 | 19 | 19 | 19 | 80,7% |
| `set_000100` | 21,0 | 15 | 16 | 16 | 17 | 17 | **18** | 85,6% |
| `set_000150` | 10,8 | 7 | 8 | 8 | 9 | 9 | 9 | 83,3% |
| `set_000200` | 25,0 | 17 | 17 | 19 | 20 | 20 | 20 | 80,0% |
| `set_000250` | 42,0 | 30 | 33 | 33 | 36 | 36 | 36 | 85,7% |
| `set_000300` | 21,9 | 16 | 17 | 17 | 18 | 18 | 18 | 82,2% |
| `set_000350` | 12,1 | 9 | 9 | 9 | 9 | 9 | **10** | 82,9% |
| `set_000400` | 36,9 | 28 | 29 | 30 | 31 | 32 | 32 | 86,7% |
| `set_000450` | 36,4 | 26 | 25 | 28 | 29 | 29 | 29 | 79,8% |
| `set_000500` | 12,9 | 9 | 10 | 10 | 10 | 10 | 10 | 77,8% |
| `set_000550` | 12,5 | 9 | 9 | 9 | 10 | 10 | 10 | 80,1% |
| `set_000600` | 37,1 | 25 | 29 | 29 | 31 | 32 | 32 | 86,2% |
| `set_000650` | 18,9 | 13 | 15 | 15 | 16 | 16 | 16 | 84,8% |
| `set_000700` | 35,0 | 26 | 27 | 27 | 28 | 28 | **29** | 82,9% |
| `set_000750` | 11,0 | 8 | 8 | 9 | 9 | 9 | 9 | 81,7% |
| `set_000800` | 17,6 | 12 | 13 | 13 | 14 | 14 | 14 | 79,6% |
| `set_000850` | 16,8 | 12 | 13 | 13 | 14 | 14 | 14 | 83,3% |
| `set_000900` | 20,5 | 15 | 16 | 16 | 17 | 17 | 17 | 83,0% |
| `set_000950` | 28,8 | 21 | 22 | 22 | 23 | 24 | 24 | 83,5% |

#### Tinh chỉnh trước v8 (v5-v7)

Thử nghiệm tinh chỉnh (`scripts/tune_sparrow.py`, 6 bộ, 50 giây cho n+1 bộ, đo độ dài dải so với tấm vải):

| Cách dùng 20 luồng | Dải TB | Ghi chú |
|---|---|---|
| 5 lượt × 4 luồng, xếp từ đầu | 102,5% | tốt nhất ở bộ ít bộ (n+1 = 9, 16) |
| 2 × 10, xếp từ đầu | 103,0% | |
| 5 × 4, nối từ n bộ + 1 bộ | 102,9% | |
| 2 × 10, nối từ n bộ + 1 bộ | 102,5% | tốt nhất ở bộ nhiều bộ (n+1 = 14, 23, 30, 31) |
| 10 × 2, nối | 103,8% | chia quá vụn |

→ v5 chạy cả hai kiểu song song (3 lượt "tiếp" + 2 lượt "nối") và chỉ thử số bộ ≤ 84% trần diện tích
(v4 chưa bao giờ vượt 81,3%), các lượt thừa làm seed phụ.

Ghi chú: ở hầu hết các bộ, dải cho n+1 bộ chỉ còn dài hơn tấm vải 1-3% sau 2 phút; muốn lên thêm bộ nữa cần thuật toán
nén tốt hơn chứ không chỉ thêm thời gian (vd. `set_000000`: 30 bộ cần dải 6000 mm, tốt nhất đạt 6066 mm).

Tinh chỉnh khối (`scripts/tune_blocks.py`, 6 bộ, 45 giây, đo "số bộ lẻ" = 6000 mm ÷ mm/bộ tốt nhất):

| Cấu hình | Tổng n (6 bộ) | Số bộ lẻ so với cấu hình tốt nhất từng bộ |
|---|---|---|
| 5 lượt × 4 luồng, khối ~30 mảnh | **91** | **99,8%** |
| 5 × 4, khối ~60 mảnh (v6) | 90 | 98,9% |
| 5 × 4, khối ~120 mảnh | 88 | 98,9% (nhưng tốt nhất ở `set_000950`) |
| 10 × 2, 5 cỡ khối × 2 seed | 89 | 98,8% |
| 10 × 2, 10 cỡ khối | 89 | 98,1% |

### Đã thử giữa v8 và v9 nhưng không giữ

Các thử nghiệm dưới đây đều nằm trong mức may rủi:

| Thử nghiệm | Tổng n (20 bộ) | Ghi chú |
|---|---|---|
| v8 | **393** | |
| Pha 2 gộp 2 khối đã trượt thành 1 khối rồi cho sparrow chạy tiếp | 392 | `set_000450` +1, `set_000400` và `set_000950` -1 (thiếu 17 mm; pha 1 kém may) |
| Pha 1 dài hơn: 70% thời gian thay vì 45% | 392 | `set_000600` -1 (đạt 31,93 "bộ lẻ") |
| v8 chạy lại, không đổi gì | 394 | `set_000450` 30, `set_000700` 29 nhưng `set_000600` 31: cùng một solver lệch ±1 bộ chỉ vì seed; 403,26 "bộ lẻ" |
| v8 với sparrow bản SIMD | 393 | 402,59 "bộ lẻ", tốt hơn ở 9/20 bộ đề; xem dưới |

#### May rủi giữa các lần chạy

Pha 2 chỉ thêm được 1 bộ ở ~2/20 bộ đề; phần lớn kết quả đến từ pha 1. Nhiều bộ đề nằm sát ngưỡng (vd. `set_000600`
31,93, `set_000350` 9,95, `set_000700` 28,95 "bộ lẻ"), nên chạy lại có thể lệch ±1 bộ chỉ vì seed. Log của solver giờ in
"số bộ lẻ của các khối" (n + phần bộ tiếp theo đã vừa chỗ trống) để so cài đặt mượt hơn so với n.

#### Khởi động lại ở pha 1

Khởi động lại ở pha 1 (`scripts/tune_restart.py`, 4 trường hợp, 40 giây, 5 luồng cùng một cỡ khối; độ dư so với khối
ngắn nhất từng thấy, thấp hơn là tốt hơn): 1 lượt 40 s **0,89%**, 2 lượt 20 s 1,95%, 3 lượt 13 s 2,12%, 1 lượt 20 s rồi
khởi đầu ấm 20 s 1,13%. Lượt dài thắng rõ, nên pha 1 giữ một lượt dài cho mỗi cỡ khối.

#### Cài đặt của sparrow

Cài đặt của sparrow (`scripts/tune_sparrow_cfg.py`, 40 giây, 5 seed, độ dư của khối tốt nhất / trung vị):

| Cài đặt | 4 trường hợp lượt 1 | 4 trường hợp lượt 2 |
|---|---|---|
| Mặc định (80% khám phá, 20% nén) | 0,91% / 2,30% | 0,70% / 1,82% |
| 60% khám phá | 0,79% / 2,19% | 0,73% / 1,96% |
| 40% khám phá | | 0,62% / 1,77% |
| 90% khám phá | 0,88% / 2,48% | |
| Không đơn giản hoá hình mảnh | 1,36% / 2,92% | |
| Không lấp khe hẹp | 0,84% / 2,61% | |
| Tắt cả hai | 1,47% / 2,90% | |

Chia thời gian khám phá/nén không đổi gì rõ (±0,1%, đổi chiều giữa hai lượt). Đơn giản hoá hình (phình mảnh ≤ 0,1% diện
tích) nên giữ: tắt nó thì sparrow chậm hẳn (36-51 đỉnh/mảnh) và khối dài hơn ~0,5%. Đo trên đáp án v8, khoảng cách tới mảnh
gần nhất có trung vị 1,07-1,18 mm (luật: ≥ 1 mm), nên phần vải mất vì mảnh phình chỉ cỡ 0,2%.

#### Lấp lỗ và trượt mối nối theo hình chính xác

Lấp lỗ: xếp xong vẫn còn ~15% vải trống, nên đã thử đặt thêm một bộ, mảnh lớn vào dải cuối tấm, mảnh nhỏ vào lỗ giữa
các mảnh (lưới 0,5 mm, tìm chỗ bằng tích chập FFT, 72 góc xoay). Không thêm được bộ nào. Các lỗ chỉ chứa ~3% diện tích một
bộ, toàn mảnh nhỏ. Ở các bộ đề sát ngưỡng, mảnh lớn nhất xoay kiểu gì cũng rộng hơn dải cuối: `set_000700` 190,8 mm so
với 155 mm còn lại, `set_000000` 177,9 so với 154, còn `set_000600` chỉ dư 1,7 mm. Trượt mối nối theo hình chính xác (thay
cho dải 0,25 mm) chỉ được thêm ~0,13 mm mỗi mối nối, nên cũng không giữ.

#### Pha 2 chạy lại từ đầu

Pha 2 chạy lại từ đầu (seed mới, tới hết giờ) thay vì chạy tiếp từ khối tốt nhất: thử riêng thì nén được nhiều hơn
(`scripts/tune_phaseb.py`, 6 trường hợp, 55 giây, khởi đầu từ khối trung vị: chạy lại 1,46%, chạy tiếp 1,04%, nửa nọ nửa
kia 1,19%), nhưng chạy cả 20 bộ chỉ được **392** (`set_000350` +1, `set_000400` và `set_000600` -1). Trong solver thật,
khối của pha 1 là khối tốt nhất trong 5 cỡ (đã "may"), nên lượt mới khó thắng nó; nên giữ cách chạy tiếp.

#### Chia luồng CPU

Chia 20 luồng CPU cho sparrow (`scripts/tune_sparrow_cfg.py --slots --workers`, 6 trường hợp, 40 giây, độ dư của khối
tốt nhất so với khối ngắn nhất từng thấy ở mọi cách chia): 5 lượt × 4 luồng **0,75%**, 3 × 7 0,79%, 4 × 5 1,06%, 7 × 3
1,82%, 2 × 10 1,89%. Giữ 5 × 4.

#### Thay đổi nhỏ được giữ

Giữ lại một thay đổi nhỏ: solver nền (mức sàn, ~6 giây) giờ chạy trên luồng chính trong lúc sparrow xếp các khối, nên
sparrow có thêm ~6 giây.

#### Khối tuần hoàn

Đo trên khối của sparrow, mép trái và mép phải mỗi khối hở trung bình ~10 mm so với thành
thẳng; trượt các khối sát nhau chỉ lấy lại 2-4 mm, nên mỗi mối nối còn ~15-26 mm gần như trống (2,6-5% chiều dài khối).
Đã sửa sparrow để xếp "tuần hoàn": mỗi mảnh phải tránh cả bản sao của mọi mảnh lệch đúng một chu kỳ, nên các khối lặp lại
khớp vào nhau, không còn mép thẳng. Đáp án hợp lệ (khe ≥ 1,02 mm cả giữa các bản sao), nhưng sparrow tìm kém hơn hẳn:
sau 38 giây, chu kỳ dài hơn khối thường 0-8% (`set_000000`, `set_000100`, `set_000600`, `set_000850`); cho gấp 3 thời gian
vẫn dài hơn 0,9-2,5%. Bắt đầu từ khối thường rồi ép tuần hoàn thêm 20 giây: ngắn thêm ~0,2%, so với ~0,1% khi chạy tiếp
như cũ, vẫn trong mức may rủi. Nên bỏ hướng này; sparrow giữ nguyên bản vá cũ.

#### Giới hạn góc xoay

Giới hạn góc xoay (`scripts/tune_sparrow_cfg.py --configs base d4 d8 aligned`, 6 trường hợp, 40 giây, 5 seed, 2 lượt;
độ dư của khối tốt nhất / trung vị): xoay tự do **0,77% / 2,56%**, căn cạnh dài nhất theo mép vải (`aligned`: 2 cạnh dài
nhất × 4 góc vuông) 1,32% / 2,61%, 8 góc 2,75% / 4,11%, 4 góc 2,99% / 4,06%. Giữ xoay tự do: sparrow cần các góc lệch
nhỏ (các mảnh trong đề vốn lệch 0-2° so với trục) để mảnh khớp chặt.

#### sparrow bản SIMD

Build với `--features simd`, `-C target-cpu=x86-64-v3`: nhanh hơn ~30-45% (số phép thử va chạm mỗi giây khi chạy
1 tiến trình; khi chạy đủ 5 tiến trình × 4 luồng thì nhanh gấp 1,6-2 lần). Thử riêng từng khối (`scripts/tune_sparrow_cfg.py
--configs base simd`, 6 trường hợp, 40 giây, 5 seed × 2 lượt), độ dư so với khối ngắn nhất từng thấy: bản thường 1,12% (tốt
nhất) / 2,31% (trung vị), bản SIMD **0,27% / 1,53%**. Nhưng chạy cả solver trên 20 bộ thì không hơn: 393 bộ, 402,59 "bộ lẻ" so
với 394 bộ, 403,26 "bộ lẻ" của bản thường chạy lại cùng lúc. Có lẽ vì pha 1 chỉ có 1 seed mỗi cỡ khối nên may rủi vẫn lấn át,
còn pha 2 thì bắt đầu từ khối tốt nhất. Không đáng đổi cách build (cần cờ nightly), nên giữ bản thường. Sau đó đo lại bằng "bộ
lẻ" trên 40 bộ thì bản SIMD có lợi, nên v10 dùng nó (xem **v10 và v11**).

#### Ghép xen khối cùng cỡ và trượt từng mảnh

Ghép xen nhiều khối cùng cỡ và trượt từng mảnh (`scripts/try_compact.py`, 4 bộ sát ngưỡng, 110 giây, đo trên cùng các khối
nên không bị nhiễu seed):

\- cho ghép xen các khối cùng cỡ của seed khác (dài hơn khối ngắn nhất ≤ 2%), có khi mép khớp nhau hơn: dải n+1 bộ chỉ ngắn
thêm 0-0,3 mm;\
\- sau khi ghép, trượt từng mảnh sang trái hết mức: thêm 1,3-2,6 mm (chủ yếu do khe 1,01 thay cho 1,02 mm). Mảnh cuối dải bị
chặn bởi một chuỗi mảnh khít liền từ mép trái tấm vải, nên trượt riêng từng mảnh không rút được chiều dài.

Dải n+1 bộ vẫn dư 12-42 mm (`set_000700` 12 mm, `set_000350` 33 mm, `set_000000` 36 mm, `set_000450` 42 mm).

### Theo NOTE của nhóm

#### Các hướng trong tab NOTE

\- **Giai đoạn 1** (Bottom-Left, kiểm tra va chạm, kiểm tra hợp lệ) đã có trong `nest/blf.py` (solver nền) và
`nest/checker.py`.\
\- **BLF và multi-start** đã có: solver nền thử lại với thứ tự xáo trộn, pha 1 chạy 5 lượt sparrow song song. Local
search chính là sparrow (guided local search có trọng số).\
\- **Simulated Annealing trên thứ tự mảnh** (`scripts/try_sa_order.py`, 60 giây, giải mã bằng Bottom-Left): mục tiêu là
xếp hơn solver nền một bộ. SA làm dải ngắn đi 1,8-2,9% nhưng vẫn dài hơn tấm vải 2,5-13%:
`set_000450` 6889 → 6767 mm, `set_000000` 6338 → 6152, `set_000700` 6466 → 6286, `set_000250` 6308 → 6191.
Mỗi lần xếp thử bằng Python mất ~1 giây, nên SA chỉ thử được 41-84 cách xếp, không thêm được bộ nào.\
\- **Chọn chiến lược thích nghi** (giai đoạn 3, ML), tức chọn cỡ khối cho từng bộ đề (`scripts/block_choice.py`,
509 lượt pha 1 trong log cũ của 20 bộ đề). Kết quả là khối tốt nhất ngắn đi bao nhiêu so với hiện tại:\
&nbsp;&nbsp;&nbsp;&nbsp;\- biết trước cỡ tốt nhất và dồn cả 5 luồng vào đó: chỉ ngắn hơn 0,18%;\
&nbsp;&nbsp;&nbsp;&nbsp;\- mô hình học (đoán từng bộ đề từ 19 bộ còn lại): -0,03% và -0,06%, một cách còn dài hơn 0,23%.
  
  Nhiễu seed của một lượt là ~0,38%; muốn thêm 1 bộ ở các bộ đề sát ngưỡng cần ngắn hơn ~0,5-1%. Nên giữ cách
  hiện tại: một lượt cho mỗi cỡ khối.

#### Ablation: Model 1, 2, 3

Code ở `note/` và `scripts/ablation.py`. Làm đủ 3 giai đoạn của NOTE trên một máy xếp mới (numba,
không dùng sparrow), rồi so 3 model trên 20 bộ đo, cùng 110 giây/bộ; mọi đáp án đều qua checker.

\- **Model 1** (giai đoạn 1): Bottom-Left, mảnh xếp theo diện tích giảm dần, 4 góc xoay, không lấp lỗ.\
\- **Model 2** (giai đoạn 2): Bottom-Left-Fill (lấp cả lỗ giữa các mảnh) với điểm Best-Fit = X + bề rộng mảnh +
β × khe hở trung bình bên trái. Multi-start 10 chiến lược (thứ tự mảnh × cách chấm) song song, rồi Simulated Annealing
trên thứ tự mảnh + góc xoay từng mảnh để xếp n+1 bộ; 25% thời gian cuối là local search (không nhận bước tệ hơn).\
\- **Model 3** (giai đoạn 3): Model 2 + 2 mô hình XGBoost học trên 120 bộ train khác (không trùng 20 bộ đo):\
&nbsp;&nbsp;&nbsp;&nbsp;\- chấm vị trí ứng viên (25 470 mẫu; nhãn = độ dài dải khi đặt mảnh ở đó rồi xếp nốt bằng Best-Fit). Dùng riêng thì
xếp kém Best-Fit 3,1%, cộng thêm vào điểm Best-Fit thì tốt hơn 0,9% (20 bộ train chưa thấy), nên Model 3 dùng cách cộng;\
&nbsp;&nbsp;&nbsp;&nbsp;\- chọn chiến lược theo đặc trưng bộ đề (1 200 mẫu): chỉ thử 6 chiến lược được xếp hạng cao nhất.

| Model | Tổng n | Vải thừa (m²) | % dùng vải TB | Thời gian/bộ | Hợp lệ |
|---|---|---|---|---|---|
| Model 1: Bottom-Left | 316 | 61,29 | 66,0% | 0,8 s | 20/20 |
| Model 2: BLF + Best-Fit + multi-start + SA | 381 | 37,87 | 79,0% | 108 s | 20/20 |
| Model 3: Model 2 + XGBoost | 382 | 37,63 | 79,1% | 109 s | 20/20 |
| v8 (sparrow + khối) | **393** | **32,62** | **81,9%** | 105 s | 20/20 |

\- Giai đoạn 2 mang lại gần hết: +65 bộ so với Model 1, hơn ở cả 20 bộ đề. Chủ yếu nhờ lấp lỗ và Best-Fit; SA chỉ thêm được
bộ ở 6/20 bộ đề.\
\- ML: Model 3 hơn Model 2 đúng **1 bộ** (`set_000600` 30 → 31), bằng ở 19 bộ còn lại. Chiến lược có ML cho đáp án tốt nhất ở
9/20 bộ đề, nhưng chỉ ở 1 bộ đề nó thêm được trọn 1 bộ. 1 bộ vẫn nằm trong mức may rủi của SA, nên đây là bằng chứng yếu; bằng chứng
rõ hơn là phép đo trên bộ train chưa thấy ở trên (+0,9% độ dài dải).\
\- Model 3 vẫn kém v8 11 bộ: xếp tham lam theo luật, dù có học, không nén chặt bằng sparrow (tối ưu liên tục,
xoay tự do). Solver chính vẫn là sparrow + khối.

### Trần: cho v8 chạy lâu gấp 10 lần

Chỉ để đo, vì vượt giới hạn 2 phút: `python scripts/bench_sparrow.py --time 1100
--tag sparrow_v8x10 --only set_000000 set_000100 set_000200 set_000250 set_000300`, 5 bộ sát ngưỡng. "mm/bộ" là chiều dài
của khối ngắn nhất (tính theo mỗi bộ), so với trung bình 2 lần chạy 110 s (v8 chạy lại và v8 SIMD):

| Bộ | mm/bộ, 110 s (2 lần) | mm/bộ, 1100 s | Dày hơn | n, 110 s | n, 1100 s ("bộ lẻ") |
|---|---|---|---|---|---|
| `set_000000` | 194,9 / 193,6 | 192,0 | +1,2% | 30 / 31 | **31** (31,38) |
| `set_000100` | 339,6 / 343,1 | 336,0 | +1,6% | 17 / 17 | 17 (17,90) |
| `set_000200` | 292,2 / 290,7 | 288,0 | +1,2% | 20 / 20 | 20 (20,89) |
| `set_000250` | 164,3 / 165,5 | 162,9 | +1,2% | 36 / 36 | **37** (37,06) |
| `set_000300` | 318,7 / 323,7 | 318,3 | +0,9% | 18 / 18 | 18 (18,89) |
| Tổng | | | **+1,2%** | 121 / 122 | 123 |

Gấp 10 lần thời gian chỉ làm khối dày thêm ~1,2%, và phần lớn đến từ pha 1 (một lượt sparrow ~490 s thay vì ~45 s): ở
mốc 550 s đã có ~4/5 phần tăng, 550 s sau chỉ thêm ~0,2%. Tính ra mỗi lần gấp đôi thời gian được ~0,35%, nên bản SIMD (nhanh
1,6-2 lần) chỉ lợi ~0,3%, chìm trong may rủi ±1 bộ. Nếu cả 20 bộ đều dày thêm 1,2% thì tổng là **399 bộ (~83,7%)**: đây
là trần của cách làm hiện tại kể cả khi máy nhanh gấp 10 lần; muốn hơn phải có cách xếp mới, không phải chỉ chạy lâu hơn.

### Đầu vào lạ và máy yếu

Đề (bản 08/12) ghi bộ test chung kết "dùng khác đường viền hoặc khác khoảng giá trị" so với 1000 bộ train. Bộ nào lỗi
hoặc quá 2 phút bị tính cả tấm vải là vải thừa, và máy chấm chưa công bố. Vì vậy đã thử v8 ở ngoài vùng của bộ train.

#### 18 đầu vào lạ

`scripts/stress_inputs.py` tạo các đầu vào nằm trong giới hạn của đề (tới 30 loại và 40 mảnh mỗi bộ, 3-256 đỉnh, hình
tròn). `scripts/stress_run.py` chạy từng đầu vào như máy chấm: tiến trình mới, tính cả thời gian khởi động Python, giới
hạn 2 phút, rồi chấm bằng checker. Số trong bảng là của v9, chỗ nào khác v8 thì ghi thêm số của v8:

| Đầu vào | Nội dung | Mảnh/bộ | Trần diện tích | n | Vải dùng |
|---|---|---|---|---|---|
| `statement_example` | ví dụ trong đề: 2 chữ nhật 60 × 80, 1 hình tròn r = 50 | 3 | 515,6 | 440 | 85,3% |
| `small_set_7500` | vuông 40 mm, tam giác vuông cạnh 40 mm | 2 | 3750 | **3295** (v8 3208) | 87,9% |
| `one_circle_7000` | 1 hình tròn r = 20 | 1 | 7162 | 5157 | 72,0% |
| `circles` | 6 hình tròn r = 30-150 | 6 | 72,3 | **61** (v8 60) | 84,3% |
| `pants_circles` | `set_000000` thêm 3 hình tròn | 15 | 32,0 | **28** (v8 27) | 87,4% |
| `collinear` | đa giác có đỉnh thẳng hàng | 4 | 71,8 | 67 | 93,4% |
| `max40_types30` | 30 loại, 40 mảnh/bộ | 40 | 14,5 | 11 | 76,1% |
| `v256_negative` | hình sao 256 đỉnh, toạ độ âm | 8 | 54,1 | 32 | 59,1% |
| `thin_slivers` | dải 1000 × 3 và 3000 × 5 mm, kèm hình sao | 6 | 157,0 | 66 | 42,0% |
| `big_pieces` | 3 mảnh rộng ~1000-1400 mm | 3 | 4,1 | 2 | 48,9% |
| `huge_one_set` | 1 mảnh 5000 × 1400, 1 vuông 50 | 2 | 1,3 | 1 | 77,8% |
| `too_large` | mảnh 6300 × 20, dài hơn đường chéo tấm vải | 2 | 71,4 | 0 (đúng) | 0% |
| `scale040_000250` | `set_000250` thu nhỏ 0,4 lần | 27 | 262,5 | 215 | 81,9% |
| `scale050_000150` | `set_000150` × 0,5 | 30 | 43,2 | 35 | 81,0% |
| `scale060_000000` | `set_000000` × 0,6 | 12 | 99,6 | **86** (v8 85) | 86,3% |
| `scale150_000300` | `set_000300` × 1,5 | 31 | 9,7 | 8 | 82,2% |
| `scale250_000700` | `set_000700` × 2,5 | 11 | 5,6 | 4 | 71,5% |
| `scale400_000000` | `set_000000` × 4 | 12 | 2,2 | 1 | 44,6% |

\- Cả 18 đầu vào đều hợp lệ. Lâu nhất là 107,3 giây với v9 (v8: 109,9 giây), kể cả khởi động Python.\
\- v9 hơn v8 ở 4 đầu vào, không kém ở đầu vào nào.\
\- Mảnh quần thu nhỏ (×0,4 đến ×0,6, tới ~5800 mảnh) vẫn dùng 81-86% vải như bộ train.\
\- Mảnh phóng to (×2,5, ×4) chỉ còn vài bộ trên tấm vải; thêm 1 bộ nữa cần ~90% vải, nên mất nhiều vì làm tròn.\
\- Dải dài 3000 mm chỉ dùng 42% vải, vì khối nào cũng dài ≥ 2600 mm. Hiếm với rập quần nên để lại.

#### Khối nhiều mảnh hơn khi mảnh nhỏ

Chỗ yếu là mảnh nhỏ và đều. Với vuông và tam giác 40 mm, khối ~30 mảnh chỉ là một cột dài 42 mm, và mối nối giữa ~160 cột
làm mất nhiều vải: chỉ dùng 72%. So cỡ khối bằng `scripts/tune_blocks.py --inputs out/stress/inputs` (45 giây, 5 lượt × 4
luồng, n ghép được từ các khối):

| Đầu vào | ~30 mảnh/khối | ~60 | ~120 | ~240 |
|---|---|---|---|---|
| `one_circle_7000` | 4448 | 4836 | 5156 | 5566 |
| `small_set_7500` | 2363 | 2671 | 3224 | 3267 |
| `statement_example` | 412 | 432 | 443 | 410 |
| `scale040_000250` | 212 | 212 | 212 | |
| 4 bộ train có mảnh nhỏ nhất | 137 | 136 | 137 | |

Khối to hơn có lợi khi mảnh nhỏ và đều. Nhưng khối to quá thì cuối tấm vải khó lấp: ở ~240 mảnh, ví dụ trong đề tụt còn
410 bộ dù số bộ lẻ vẫn tăng. Quy tắc giữ lại: "khổ vải / cỡ mảnh" (cỡ mảnh = căn của diện tích trung bình một mảnh) vượt
trung vị bộ train (11,2) bao nhiêu lần thì số mảnh mỗi khối tăng bấy nhiêu lần. Vuông + tam giác: **2700 → 3208 bộ**
(85,5%). Hình tròn r = 20 chưa lên: khối ~113 hình tròn chỉ ngang solver nền (5157 so với 5163). Trong 20 bộ đo chỉ
`set_000300`, `set_000900` đổi cỡ khối và vẫn được 18, 17 bộ, nên tổng 393 giữ nguyên.

#### Máy ít luồng

v8 dùng (số luồng của máy - 2) luồng và chia thành các lượt sparrow 4 luồng. Máy 8 luồng còn 6 luồng, tức 1 lượt × 4:
chỉ thử được 1 cỡ khối và bỏ phí 2 luồng. Khi các khối cùng một cỡ không ghép được n+1 bộ, pha 2 không có việc gì làm và
solver trả kết quả ở giây ~44. Đo 10 bộ (`set_000000` … `set_000900`, cách nhau 100), mỗi bộ 110 giây:

| Cách chia | Tổng n | Ghi chú |
|---|---|---|
| 6 luồng, 1 lượt × 4 (v8 cũ) | 213 | 6/10 bộ dừng ở giây ~44 |
| 6 luồng, 2 × 3 | 215 | |
| 6 luồng, 3 × 2 | 216 | |
| 6 luồng, bản sửa (tự chọn 3 × 2) | 216 | đủ ~105 giây mọi bộ |
| 20 luồng, 5 × 4 (máy đo) | 218 | |
| **v9**, 6 luồng (3 × 2) | **221** | ≤ 104,4 giây |
| **v9**, 20 luồng (5 × 4) | **221** | cùng số bộ với 6 luồng ở cả 10 bộ đề |

Sửa: mỗi lượt bớt luồng để luôn có ≥ 3 lượt song song (20 luồng vẫn 5 × 4); và khi pha 2 bí, solver xếp thêm các cỡ khối
chưa thử thay vì dừng. Với chỉ 1 luồng, v8 được 30 và 31 bộ ở `set_000000` và `set_000400` (20 luồng: 30 và 32).

v9 với 6 luồng hơn v8 với 6 luồng ở 5/10 bộ đề, không kém ở bộ nào. Đây là giả lập: giới hạn 6 luồng trên máy đo, nên máy thật có
nhân chậm hơn vẫn có thể được ít bộ hơn.

#### Khi không có sparrow

`sparrow.exe` phải build từ mã nguồn (Rust) và không nằm trong repo. Thử lệnh thi (110 giây) khi thiếu sparrow: trước
đây solver **lỗi `FileNotFoundError` và không ghi đáp án**, tức bộ đó bị tính cả tấm vải. Lần thử 30 giây không lộ lỗi
này, vì 30 giây quá ngắn nên solver không khởi động sparrow.

Sửa: khi sparrow không khởi động được, hoặc mọi lượt sparrow đều lỗi, solver dùng thời gian còn lại cho Model 2 theo NOTE
(`python -m note.solver ... --until`). Model 2 chạy trong tiến trình riêng, nhận một mốc giờ tuyệt đối (để thời gian
khởi động Python, numba và 20 tiến trình con cũng được tính) và bị dừng cả cây tiến trình đúng hạn, vì bước multi-start
của nó không theo dõi đồng hồ: với 7500 bộ nó chạy quá 6 phút. Nếu Model 2 không chạy được (thiếu numba, hết bộ nhớ),
solver nền chạy nốt thời gian còn lại. Đáp án nền luôn được giữ.

| Trường hợp (lệnh thi, 110 giây) | Trước | Bây giờ |
|---|---|---|
| `set_000000`, đủ sparrow | 30 bộ | 30 bộ |
| `set_000000`, thiếu sparrow | lỗi, không có đáp án | 29 bộ (Model 2), 100,8 giây |
| `set_000000`, sparrow chạy nhưng luôn lỗi | 26 bộ (solver nền), dừng ở giây 8,6 | 29 bộ (Model 2), 100,6 giây |
| `set_000000`, thiếu sparrow và numba | lỗi, không có đáp án | 27 bộ (solver nền), 108,5 giây |
| `small_set_7500`, thiếu sparrow | lỗi, không có đáp án | Model 2 bị dừng đúng hạn; 2701 bộ (solver nền), 107,8 giây |

Bộ nhớ: lần thử đầu Model 2 bị hết bộ nhớ. Mỗi tiến trình con giữ chỗ (commit) ~1,5 GB, nên 20 tiến trình cần ~30 GB,
dù chỉ dùng thật ~170 MB mỗi tiến trình. Riêng `import numpy` đã giữ chỗ 0,71 GB: OpenBLAS cấp sẵn bộ đệm cho cả 22 luồng
CPU trong mỗi tiến trình. Model 2 không dùng BLAS, nên tiến trình dự phòng chạy với `OPENBLAS_NUM_THREADS=1`: mỗi tiến
trình còn 0,18 GB (4 tiến trình: 6,65 → 0,69 GB).
