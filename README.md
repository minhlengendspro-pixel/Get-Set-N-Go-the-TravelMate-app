#  TravelMate AI — Get-Set-N-Go 

Ứng dụng lập kế hoạch du lịch thông minh và bảo vệ an toàn ẩm thực tại Việt Nam, kết hợp Backend **FastAPI**, Frontend **Streamlit** và cơ sở dữ liệu **MongoDB Atlas**.

## 1. Kiến trúc & Các module chính

- **Module 1 — Input & Context:** Thu thập điểm đến, chế độ du lịch (`solo`, `couple`, `family`, `random`), ngân sách, số ngày (`1–30`), dị ứng, 21 nhãn sở thích chuẩn và mô tả tự do (`user_text`), tính trọng số tag và lưu sở thích người dùng.
- **Module 2 — Safety Pruning & Foods:** Lọc cắt tỉa nhà hàng an toàn theo danh sách dị ứng nhóm, giới hạn ngân sách và tra cứu đặc sản địa phương.
- **Module 3 — Place Recommendation:** Gợi ý điểm tham quan theo sở thích & chế độ du lịch, cung cấp danh sách tỉnh/thành và kho ảnh địa danh nội bộ (`frontend/assets/places/`).
- **Module 4 — Scheduler, Random Challenge & Search History:** Lập lịch trình theo ngày bằng Simulated Annealing, quay thử thách ngẫu nhiên toàn quốc và lưu/xem lại lịch sử tìm kiếm.

## 2. Cấu hình MongoDB Atlas & Biến môi trường

1. Không lưu `MONGO_URI` trực tiếp trong mã nguồn. Hãy sử dụng tệp mẫu `.env.example`:
   - Nếu chạy **Docker Compose**: sao chép `.env.example` thành `.env` tại thư mục gốc.
   - Nếu chạy **Portable Local (Windows)**: sao chép `.env.example` thành `backend/.env` (script `setup.ps1` sẽ tự tạo sẵn nếu chưa có).
2. Điền chuỗi kết nối **MongoDB Atlas** vào `MONGO_URI` và đảm bảo địa chỉ IP máy chạy được cấp quyền trong **Network Access** trên MongoDB Atlas.

| Biến môi trường | Mặc định | Mô tả |
| :--- | :--- | :--- |
| `MONGO_URI` | *(bắt buộc)* | Chuỗi kết nối MongoDB Atlas (`mongodb+srv://...`) |
| `DATABASE_NAME` | `get_set_n_go_db` | Tên cơ sở dữ liệu MongoDB |
| `PREFERENCES_COLLECTION` | `User_Preferences_Test` | Collection lưu sở thích người dùng |
| `ALLOWED_ORIGINS` | `http://localhost:8501,http://127.0.0.1:8501` | Danh sách origin được phép CORS |
| `BACKEND_BASE_URL` | `http://127.0.0.1:8000` | URL Backend cho Frontend (Docker dùng `http://backend:8000`) |
| `BACKEND_PORT` | `8000` | Cổng công khai của Backend |
| `FRONTEND_PORT` | `8501` | Cổng công khai của Frontend |
| `APP_ENV` | `production` | Đặt `production` để tắt hot-reload dev trong Streamlit |

> [!IMPORTANT]
> Nếu chuỗi kết nối MongoDB Atlas cũ từng xuất hiện trong lịch sử commit trước khi đóng gói, hãy đổi mật khẩu (rotate credentials) trên MongoDB Atlas trước khi phát hành.

---

## 3. Hướng dẫn cài đặt và chạy sản phẩm

### Cách 1: Chạy bằng Docker & Docker Compose *(Khuyến nghị)*

Yêu cầu: Đã cài **Docker Desktop** (có `docker compose`).

```cmd
copy .env.example .env
```

Mở `.env` điền `MONGO_URI` của MongoDB Atlas, sau đó chạy:

```cmd
docker compose up --build
```

- Giao diện người dùng (Streamlit): `http://localhost:8501`
- Tài liệu API (Swagger UI): `http://127.0.0.1:8000/docs`
- Kiểm tra sức khỏe hệ thống: `http://127.0.0.1:8000/health`

Để dừng container:

```cmd
docker compose down
```

### Cách 2: Chạy Portable Local 1-Click trên Windows

Yêu cầu: **Python 3.10+** (khuyến nghị **Python 3.13**) đã thêm vào `PATH`.

1. **Cài đặt môi trường ảo & thư viện (chỉ cần chạy lần đầu):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File setup.ps1
   ```
2. **Cấu hình kết nối MongoDB Atlas:**
   Mở `backend\.env` và điền `MONGO_URI`.
3. **Khởi chạy ứng dụng 1-Click:**
   Nhấp đúp hoặc chạy từ CMD:
   ```cmd
   run_travelmate.bat
   ```
   Script sẽ tự khởi động Backend (`127.0.0.1:8000`), đợi Backend phản hồi rồi mở Frontend Streamlit (`localhost:8501`).

### Tạo gói phát hành sạch (`.zip`)

Để xuất tệp nén sản phẩm sạch vào `dist\TravelMate-AI-v1.0.0.zip` (tự động loại bỏ `.git`, `.venv`, `.env`, dữ liệu huấn luyện thô và tệp chat lịch sử):

```powershell
powershell -ExecutionPolicy Bypass -File build_release_zip.ps1
```

---

## 4. Danh sách API Endpoints chính

| Nhóm | Phương thức & Đường dẫn | Chức năng |
| :--- | :--- | :--- |
| Hệ thống | `GET /`, `GET /health`, `GET /docs` | Trạng thái API, kiểm tra ping MongoDB Atlas, Swagger UI |
| Input | `POST /api/input/validate`, `POST /api/input/preferences` | Chuẩn hóa ngữ cảnh/tag và lưu sở thích |
| Places | `GET /api/places/destinations`, `GET /api/places/`, `POST /api/places/recommend` | Lấy tỉnh/thành, địa điểm và gợi ý địa điểm |
| Foods | `GET /api/foods/`, `GET /api/foods/by-destination/{destination}`, `GET /api/foods/destinations`, `GET /api/foods/{food_id}` | Tra cứu đặc sản địa phương |
| Restaurants | `POST /api/restaurants/prune-safe` | Cắt tỉa nhà hàng an toàn dị ứng & ngân sách |
| Random Challenge | `POST /api/random-challenge/` | Quay thử thách ngẫu nhiên theo tỉnh hoặc toàn quốc |
| Scheduler | `POST /api/scheduler/` | Lập lịch trình du lịch theo ngày |
| Search History | `POST /api/search-history/`, `GET /api/search-history/`, `GET /api/search-history/{history_id}` | Lưu và đọc lịch sử tìm kiếm/lịch trình |

---

## 5. Kiểm thử tự động

Chạy bộ kiểm thử tự động tại thư mục gốc:

```cmd
backend\.venv\Scripts\python.exe -m unittest discover -s backend/tests -p "test_*.py" -v
```

> Lưu ý: Nếu chạy kiểm thử unit test trong môi trường không có mạng (nhưng `backend/.env` chứa `mongodb+srv://...`), có thể đặt tạm biến môi trường `MONGO_URI=mongodb://127.0.0.1:27017` để tránh trễ phân giải DNS SRV khi khởi tạo `backend.database`.

---

## 6. Khắc phục sự cố thường gặp
- **Lỗi `503` ở `/health` hoặc `MongoDB connection failed` / timeout:** Kiểm tra lại `MONGO_URI` trong `.env` / `backend/.env`, kiểm tra kết nối Internet và đảm bảo IP hiện tại đã được mở trong MongoDB Atlas Network Access.
- **Lỗi xung đột cổng `8000` hoặc `8501`:** Tắt tiến trình Uvicorn/Streamlit cũ đang chạy, hoặc đổi `BACKEND_PORT` / `FRONTEND_PORT` trong `.env` (khi dùng Docker Compose).
- **Frontend báo không kết nối được Backend:** Kiểm tra cửa sổ `TravelMate Backend` hoặc log `docker compose logs backend`; xác nhận biến `BACKEND_BASE_URL` khớp với địa chỉ Backend đang chạy.



## 7. Hướng dẫn cài đặt nhanh

Yêu cầu: Máy có sẵn Git và Python 3.10+ (khuyến nghị 3.13).

1. Clone dự án về thư mục ngắn (tránh lỗi giới hạn đường dẫn Windows)
powershell
cd D:\
git clone https://github.com/minhlengendspro-pixel/Get-Set-N-Go-the-TravelMate-app.git TravelMate
cd TravelMate

(Nếu máy không có ổ D:\, đổi cd D:\ thành cd C:\.)

2. Cài thư viện (chỉ chạy 1 lần đầu)
powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
3. Điền MONGO_URI MongoDB Atlas (giữ nguyên cặp dấu nháy đơn '...')
   $uri = 'mongodb://minhlengendspro_db_user:minhduc123@ac-witmyyy-shard-00-00.e9bvp5a.mongodb.net:27017,ac-witmyyy-shard-00-01.e9bvp5a.mongodb.net:27017,ac-witmyyy-shard-00-02.e9bvp5a.mongodb.net:27017/?ssl=true&replicaSet=atlas-u5mki4-shard-0&authSource=admin&compressors=zlib
'
(Get-Content .\backend\.env) -replace '^MONGO_URI=.*', "MONGO_URI=$uri" | Set-Content .\backend\.env -Encoding UTF8
4. Khởi chạy
powershell
.\run_travelmate.bat
