# DSC Market — Hướng dẫn cài đặt và bàn giao

Dashboard phân tích thị trường cổ phiếu Việt Nam, hiển thị dữ liệu DNSE, bản đồ nhiệt, hiệu suất ngành, biểu đồ giá và dự báo Machine Learning theo các kỳ hạn T+2, 1 tuần, 1 tháng, 6 tháng và 1 năm.

## 1. Chuẩn bị bản nén

Bản bàn giao đầy đủ cần giữ nguyên cấu trúc thư mục, gồm:

| Thành phần | Công dụng |
| --- | --- |
| Các file `.py`, `.js`, `.bat`, `.cmd` ở thư mục gốc | Source, biểu đồ tương tác và lệnh chạy |
| `.streamlit/` | Cấu hình giao diện |
| `.env.dnse` | Khóa API DNSE đã cấu hình, đi kèm theo yêu cầu của chủ dự án |
| `.env.dnse.example` | Mẫu cấu hình nếu cần thay khóa |
| `requirements-market.txt`, `requirements-ocr.txt` | Danh sách thư viện |
| `data/` | Dữ liệu giá, danh mục, phân ngành và các nguồn nghiên cứu |
| `outputs/` | Mô hình đã huấn luyện, kết quả đánh giá và dự báo có sẵn |
| Các tài liệu hướng dẫn, báo cáo | Tài liệu đối chiếu của dự án |

**Lưu ý:** `.env.dnse` là file ẩn, có thể bị phần mềm nén bỏ qua hoặc bị `.gitignore` loại khi xuất source qua Git. Kiểm tra file này thực sự nằm trong bản nén nếu bàn giao kèm khóa. Chỉ gửi bản nén có khóa qua kênh riêng cho người được phép sử dụng; không đăng công khai. README không chứa giá trị khóa.

Không bắt buộc gửi `.venv/`, `.deps/`, `.dnse_deps/`, `.model_deps/`, `.ocr_deps/`, `.pdf_deps/`, `__pycache__/`, `.revert_backups/`, `outputs/runtime/` hoặc `outputs/source_cleanup_backup/`. Đây là môi trường cài trên máy cũ, thư viện bổ sung, bộ nhớ đệm hoặc bản sao lưu. Nếu vẫn gửi các thư mục này để lưu trữ đầy đủ, người nhận nên tạo môi trường mới; không dùng lại nguyên `.venv` sau khi chuyển máy.

**Không loại toàn bộ `outputs/`: dashboard cần các file dự báo có sẵn để hoạt động ngay.** Không cần huấn luyện lại chỉ để xem giao diện.

## 2. Yêu cầu máy

- Windows 10/11, Python 64-bit. Máy phát triển hiện dùng Python **3.13.5**; nên dùng Python 3.13 để gần môi trường hiện tại.
- Kết nối Internet và khóa DNSE hợp lệ nếu cần realtime hoặc tải thêm dữ liệu.
- Dung lượng trống đủ cho bản giải nén, môi trường Python và dữ liệu phát sinh. Huấn luyện lại cần nhiều tài nguyên hơn chạy dashboard; thời gian phụ thuộc dữ liệu và cấu hình máy.
- Không cần Google Colab/GPU để mở dashboard. Các script huấn luyện hiện tại chạy trên CPU theo cấu hình trong source.

## 3. Cài đặt trên máy mới

Giải nén vào thư mục có quyền ghi, ví dụ `D:\Projects\Ngan`. Có thể đặt ở ổ khác; không bắt buộc có `D:\conda` như máy phát triển.

Mở PowerShell tại thư mục vừa giải nén, nơi chứa `start_dashboard.bat`, rồi chạy:

```powershell
py -3.13 --version
py -3.13 -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
```

Nếu lệnh `py` không tồn tại, cần cài Python và Python Launcher trước, sau đó mở lại PowerShell. Nếu dùng lệnh `python` thay thế, kiểm tra đúng Python 3.13 trước khi tạo môi trường.

### Chỉ chạy dashboard với dữ liệu và dự báo có sẵn

```powershell
& ".\.venv\Scripts\python.exe" -m pip install streamlit==1.56.0 plotly==6.7.0 pandas==2.3.3 numpy==2.4.4 dnse-sdk-openapi==2.4.1 msgpack websocket-client requests
```

Hai phiên bản Streamlit và Plotly trên tương ứng môi trường giao diện hiện tại. Biểu đồ sử dụng API component v2 của Streamlit, vì vậy không nên thay bằng bản Streamlit cũ.

### Nếu cần tải dữ liệu, chấm điểm hoặc huấn luyện lại

Cài thêm bộ thư viện đầy đủ:

```powershell
& ".\.venv\Scripts\python.exe" -m pip install -r requirements-market.txt
& ".\.venv\Scripts\python.exe" -m pip install streamlit==1.56.0 plotly==6.7.0 scikit-learn==1.8.0 joblib==1.5.3
```

Chỉ cài OCR nếu cần xử lý báo cáo tài chính dạng ảnh/PDF scan:

```powershell
& ".\.venv\Scripts\python.exe" -m pip install -r requirements-ocr.txt
```

Các lệnh trên là hướng dẫn cài theo source và thư viện hiện có; chưa được kiểm chứng bằng một lần cài mới hoàn toàn trên máy khác. Các file `requirements` hiện chưa khóa toàn bộ phụ thuộc. Nếu cần tái lập chính xác kết quả huấn luyện, cần đối chiếu phiên bản thư viện tạo mô hình; cài thành công không đồng nghĩa kết quả huấn luyện sẽ giống tuyệt đối.

Các thư mục `.dnse_deps` và `.model_deps` được một số script ưu tiên khi import. Nếu chuyển thư viện cũ sang máy mới và gặp lỗi, đổi tên các thư mục đó để script dùng thư viện đã cài trong `.venv`; không trộn tùy ý thư viện của nhiều phiên bản Python.

## 4. Cấu hình DNSE

Nếu bản bàn giao đã có `.env.dnse` thì giữ nguyên file, không cần tạo lại. Nội dung phải theo dạng:

```dotenv
DNSE_API_KEY=YOUR_API_KEY
DNSE_API_SECRET=YOUR_API_SECRET
```

Đây chỉ là giá trị minh họa. Không thay khóa thật bằng các chữ `YOUR_...` nếu file đã được cấu hình. Không thêm dấu ngoặc kép hoặc ký tự thừa vào cuối khóa.

Nếu file chưa có, sao chép mẫu rồi điền khóa trong trình soạn thảo:

```powershell
Copy-Item .env.dnse.example .env.dnse
notepad .env.dnse
```

Chỉ chạy lệnh sao chép khi chưa có file cấu hình, để tránh ghi đè khóa được bàn giao. Source cũng đọc biến môi trường `DNSE_API_KEY` và `DNSE_API_SECRET`; các biến này có ưu tiên cao hơn nội dung file.

## 5. Khởi động và tắt dashboard

Nhấp đúp **`start_dashboard.bat`**. File sẽ ưu tiên Python trong `.venv`, khởi động server và mở trình duyệt tại:

<http://127.0.0.1:8501>

- Giữ cửa sổ chạy server mở trong lúc sử dụng.
- Nhấn `Ctrl+C` trong cửa sổ đó để dừng server.
- Nếu server đang chạy, nhấp BAT sẽ mở lại trang thay vì tạo thêm server.
- Sau khi sửa source, dừng rồi chạy BAT lại vì server đang tắt theo dõi thay đổi file.

Có thể chạy thủ công bằng PowerShell:

```powershell
& ".\.venv\Scripts\python.exe" launch_dashboard.py
```

Nên dùng `launch_dashboard.py` hoặc BAT để luồng realtime được khởi động cùng server.

Nếu cần dùng các file CMD bảo trì vốn gọi lệnh `python`, hãy kích hoạt môi trường trong **Command Prompt** trước:

```bat
.venv\Scripts\activate.bat
```

## 6. Kiểm tra sau cài đặt

1. Trang mở được và hiển thị các chỉ số, bảng giá, bản đồ nhiệt, hiệu suất ngành.
2. Rê chuột hoặc nhấn điểm trên đường chỉ số để xem ngày, giá trị và mức biến động. Đường nhỏ hiện dùng 45 nến ngày gần nhất; giá realtime hiển thị riêng ở đầu ô.
3. Tìm mã cổ phiếu và đổi kỳ hạn trong khu vực dự báo ML.
4. Kiểm tra trạng thái WebSocket ở đầu trang. Cuối tuần, ngày nghỉ hoặc ngoài phiên có thể kết nối nhưng không có giao dịch mới; không phải cứ mở server là giá phải thay đổi.

Kiểm tra dữ liệu và logic realtime bằng lệnh:

```powershell
& ".\.venv\Scripts\python.exe" -B -m unittest test_market_snapshot test_realtime_market -q
```

Muốn xem dữ liệu đã lưu khi không kết nối DNSE, chạy trong PowerShell:

```powershell
$env:DSC_REALTIME_DISABLED="1"
& ".\.venv\Scripts\python.exe" launch_dashboard.py
```

Để bật lại realtime, dừng server, xóa biến trong cửa sổ hiện tại rồi chạy lại:

```powershell
Remove-Item Env:DSC_REALTIME_DISABLED -ErrorAction SilentlyContinue
& ".\.venv\Scripts\python.exe" launch_dashboard.py
```

## 7. Các dữ liệu cần giữ để chạy ngay

- `data/dnse_inventory/stocks.csv`: danh mục mã.
- `data/dnse_inventory/stock_sectors.csv`: phân ngành.
- `data/dnse_alltime/prices_daily_all.csv`: lịch sử giá chuẩn hóa mở rộng.
- `data/dnse_alltime/raw/`: dữ liệu gốc, gồm các file chỉ số dùng cho đường biểu đồ.
- `outputs/expanded/COMPLETE.json`: đánh dấu bộ mở rộng hiện có.
- Các thư mục `outputs/expanded/1w`, `1m`, `6m`, `12m`: giữ đầy đủ, đặc biệt `deployment_predictions.csv`, `training_summary.json` và các mô hình `.joblib` nếu cần chấm điểm lại.
- `outputs/expanded/t2/`: giữ đầy đủ, gồm `READY.json`, để sử dụng kỳ hạn T+2.
- `data/dnse_live/` và `data/dnse_market/`: giữ để có các snapshot, dữ liệu dự phòng và các công cụ vận hành liên quan. Snapshot cũ không đồng nghĩa dữ liệu realtime hiện tại.

Để tránh thiếu đầu vào giữa các script nghiên cứu, giữ toàn bộ dữ liệu và kết quả còn lại trong `data/` và `outputs/` khi nén.

### Các bảng trung gian đã dọn để giảm dung lượng

Các file sau đã được xóa vì có thể tạo lại: `outputs/expanded/features.pkl`, `outputs/long_horizon/features.pkl`, `outputs/research_features.pkl`, `data/dnse_alltime/normalized/features_clean.pkl` và `prices_for_features.csv`. Dữ liệu gốc, `prices_daily_all.csv`, `prices_daily_clean.csv`, mô hình và dự báo được giữ nguyên. Dashboard không cần các bảng trung gian này để mở kết quả đã có.

Trước khi chạy các thử nghiệm đọc trực tiếp `outputs/expanded/features.pkl`, tạo lại bằng:

```powershell
& ".\.venv\Scripts\python.exe" -c "import train_expanded; train_expanded.prepare()"
```

Trước khi chạy nghiên cứu dữ liệu chuẩn hóa (`train_clean_research.py`, `train_rank_portfolio.py`), chạy:

```powershell
& ".\.venv\Scripts\python.exe" build_clean_features.py
```

Hai bộ huấn luyện cũ `train_market.py`, `long_horizon.py` tạo lại bảng đặc trưng khi chạy quy trình tương ứng; cần tạo lại trước khi chạy riêng các script đánh giá phụ thuộc các bảng đó. Tạo đặc trưng có thể cần nhiều RAM và thời gian, đồng thời làm dung lượng tăng trở lại.

## 8. Cập nhật dữ liệu và mô hình

### Thành phần thử nghiệm đã gỡ khỏi bản bàn giao gọn

Đã gỡ `.deps/` (Vnstock cũ), `.ocr_deps/`, `.pdf_deps/`, thư viện CatBoost trong `.model_deps/`, các mẫu `data/raw/`, `vnstock_guest_sample/`, `dnse_probe/`, `yahoo_adjusted_30/`, cùng PDF và đầu ra OCR/text thử nghiệm trong `data/public_fundamentals/`. Các phần này không tham gia dashboard, chấm điểm hoặc cập nhật bộ mở rộng hiện tại. Bảng số liệu tài chính trích xuất, danh mục nguồn và các tài liệu thực tập được giữ lại. Danh sách chi tiết: `outputs/data_audit/unused_assets_cleanup.json`.

Source của các thí nghiệm cũ vẫn được giữ để tham khảo. Nếu muốn chạy lại, cần cài thư viện và tải lại dữ liệu tương ứng, không chạy trực tiếp khi đầu vào đã bị dọn:

```powershell
# Chỉ cài nhóm thực sự cần dùng lại
& ".\.venv\Scripts\python.exe" -m pip install vnstock
& ".\.venv\Scripts\python.exe" -m pip install catboost
& ".\.venv\Scripts\python.exe" -m pip install -r requirements-ocr.txt
& ".\.venv\Scripts\python.exe" -m pip install pypdf
```

PDF gốc và dữ liệu Yahoo cần tải lại từ các script thu thập tương ứng; việc khôi phục phụ thuộc nguồn còn cung cấp dữ liệu. Không cần cài các thư viện trên khi chỉ mở dashboard hiện tại.

Realtime cập nhật phần hiển thị; **không tự huấn luyện lại mô hình**. Dự báo ML dùng nến ngày đã hoàn tất.

Chỉ cập nhật phân ngành và snapshot thị trường: chạy `update_market_data.bat` trong môi trường đã kích hoạt. Thao tác này không huấn luyện mô hình.

Cập nhật lịch sử và chấm điểm bằng mô hình triển khai đã có:

```powershell
& ".\.venv\Scripts\python.exe" refresh_expanded.py
```

Chạy lại quy trình tải lịch sử, huấn luyện và đánh giá toàn bộ: chạy `refresh_all_data.cmd` trong môi trường đã kích hoạt. Quy trình này tốn thời gian, gọi API và có thể ghi lại các kết quả hiện tại; nên sao lưu `data/` và `outputs/` trước khi chạy. Không cần chạy bước này để kiểm tra giao diện.

`run_data_service.cmd` là dịch vụ cập nhật riêng, có lịch xử lý sau 18 giờ ngày thường. Không bắt buộc chạy để xem dashboard; không khởi động thêm dịch vụ này nếu chỉ cần thử giao diện vì dịch vụ cũng tạo kết nối DNSE.

## 9. Lỗi thường gặp

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| BAT báo không có Streamlit | Kiểm tra `.venv/Scripts/python.exe` và cài thư viện bằng chính Python đó. |
| Trang báo dữ liệu đang được chuẩn bị | Kiểm tra đã giải nén đủ `data/`, `outputs/expanded/` và các file nêu ở mục 7. |
| Không có T+2 | Kiểm tra bộ `outputs/expanded/t2/`, nhất là `READY.json` và dự báo triển khai. |
| Biểu đồ không hiện hoặc lỗi component | Kiểm tra Streamlit 1.56.0, Plotly 6.7.0, file `smooth_plotly.js` và quyền ghi vào `outputs/runtime/`. |
| WebSocket lỗi xác thực | Kiểm tra khóa, biến môi trường ưu tiên và quyền dữ liệu của tài khoản; không gửi ảnh/log có khóa lên nơi công khai. |
| WebSocket lỗi giới hạn | Dừng các phiên dashboard/dịch vụ DNSE khác đang dùng cùng khóa; kiểm tra hạn mức tài khoản. |
| Giá không đổi | Xem ngày dữ liệu và trạng thái kết nối, kiểm tra thị trường có đang giao dịch hay không. |
| Cổng 8501 bị chiếm | Dừng server cũ trong cửa sổ đã mở; kiểm tra ứng dụng đang dùng cổng trước khi dừng tiến trình. |
| Nạp mô hình `.joblib` lỗi | Kiểm tra phiên bản Python, scikit-learn, XGBoost, NumPy và các thư mục thư viện cũ ưu tiên import. Chỉ nạp mô hình từ nguồn tin cậy. |

Giao diện hiện tại là `dashboard_complete.py`; `dashboard.py` là bản cũ để đối chiếu. Dự án báo cáo số đo đánh giá thực tế, không cam kết accuracy 85% cho mọi kỳ hạn hoặc mọi giai đoạn.
