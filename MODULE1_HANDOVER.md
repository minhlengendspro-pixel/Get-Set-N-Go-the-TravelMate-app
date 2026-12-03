# TravelMate AI – Module 1: Input & Context

## 1. Phạm vi và phiên bản bàn giao

Module 1 chịu trách nhiệm thu thập và kiểm tra thông tin chuyến đi, chuẩn hóa sở thích thành tag, xác định trọng số tag theo mode và lưu sở thích. Input Score là trọng số ưu tiên tag, không phải điểm xếp hạng địa điểm. Việc lọc an toàn, xếp hạng địa điểm, Random Challenge và lập lịch thuộc các module khác.

- Repository: https://github.com/minhlengendspro-pixel/Get-Set-N-Go-the-TravelMate-app
- Nhánh bàn giao: `frontend`.
- Module 1 chạy độc lập qua `frontend/input_preview.py`. Chưa ghép vào `frontend/app.py` chính thức.

## 2. Các file chính

| File | Vai trò |
| `backend/models/input_context.py` | Pydantic Model của Request và Response |
| `backend/config/tag_config.py` | Danh mục 21 tag chuẩn |
| `backend/config/mode_config.py` | Trọng số mặc định và ưu tiên theo 4 mode |
| `backend/services/tag_parser.py` | Chuẩn hóa văn bản, nhận diện từ khóa, loại tag trùng |
| `backend/services/input_score.py` | Tính trọng số cho các tag đã nhận diện |
| `backend/models/user_preferences.py` | Model lưu sở thích |
| `backend/services/user_preferences_service.py` | Tạo UserPreferences; lưu, đọc, cập nhật document |
| `backend/routes/input.py` | Hai endpoint Validate và Preferences |
| `frontend/input_form.py` | Form nhập liệu, trả `(submitted, payload)` |
| `frontend/input_api.py` | Gửi HTTP POST, xử lý lỗi và kiểm tra Response |
| `frontend/input_preview.py` | Giao diện kiểm thử độc lập; hiển thị kết quả và lưu sở thích |
| `frontend/input_integration.py` | Chuyển dữ liệu sang Recommendation và Scheduler |
| `backend/tests/` | Kiểm thử tự động và bài kiểm thử MongoDB thật riêng |

## 3. Cài đặt và chạy trên Windows CMD

Chạy tại thư mục gốc của repository, trên nhánh `frontend`, trong môi trường Python đã kích hoạt (Python 3.10 trở lên; Pydantic v2). Nếu thiếu thư viện, cài:

```cmd
python -m pip install -r backend/requirements.txt -r frontend/requirements.txt
python -m pip install httpx "pydantic>=2,<3"
```

`httpx` dùng cho FastAPI TestClient. Các requirements hiện tại chưa khóa toàn bộ phiên bản thư viện; cần thống nhất môi trường khi tích hợp.

**CMD 1 – Backend:**

Nếu muốn sử dụng chức năng lưu sở thích, thiết lập biến môi trường bằng URI MongoDB thử nghiệm được nhóm cấp quyền (không sử dụng thông tin đăng nhập đã bị lộ):

```cmd
set /p "TRAVELMATE_MONGO_URI=Nhap MongoDB URI: "
python -c "import os; print(bool(os.getenv('TRAVELMATE_MONGO_URI')))"
python -m uvicorn backend.main:app --reload
```

Lệnh kiểm tra chỉ cho biết biến có giá trị không rỗng, chưa xác nhận kết nối MongoDB. URI nhập bằng CMD có thể hiện trên màn hình; không chia sẻ màn hình chứa bí mật. Biến chỉ có hiệu lực trong CMD hiện tại và tiến trình con. API Validate không cần URI. Không đưa URI, mật khẩu hoặc file cấu hình chứa bí mật lên GitHub.

Swagger: http://127.0.0.1:8000/docs

**CMD 2 – Frontend:**

```cmd
python -m streamlit run frontend/input_preview.py
```

Không cần thiết lập URI MongoDB trong CMD chạy Frontend. Preview sử dụng ba điểm đến thử nghiệm cố định; khi ghép ứng dụng chính, tái sử dụng danh sách lấy từ API Places của nhóm.

## 4. API Contract

Base URL local: `http://127.0.0.1:8000`.

Cả hai endpoint nhận cùng một Request JSON:

| Trường | Kiểu | Quy tắc |
|---|---|---|
| `destination` | string | Bắt buộc; Model hiện tại chưa kiểm tra chuỗi rỗng |
| `mode` | string | Bắt buộc: `solo`, `couple`, `family`, `random` |
| `interests` | list[string] | Mặc định `[]`; chỉ nhận các tag chuẩn trong SUPPORTED_TAGS |
| `budget` | integer hoặc null | Mặc định `null`; số nguyên không âm, đơn vị VNĐ; 0 khác null |
| `duration` | integer | Bắt buộc; từ 1 đến 30 ngày |
| `allergies` | list[string] | Mặc định `[]`; chỉ thu thập, chưa xác nhận an toàn thực phẩm |
| `user_text` | string | Mặc định chuỗi rỗng; tối đa 30 từ theo `split()` |

Ví dụ Request:

```json
{
  "destination": "Đà Nẵng",
  "mode": "family",
  "interests": ["biển đảo", "vui chơi giải trí"],
  "budget": null,
  "duration": 3,
  "allergies": ["tôm", "cua"],
  "user_text": "Mình thích nghỉ ngơi"
}
```

### POST /api/input/validate

Kiểm tra dữ liệu, chuẩn hóa tags và tính tag_weights; không ghi MongoDB. HTTP 200 khi thành công:

```json
{
  "success": true,
  "message": "Input data is valid",
  "data": {
    "destination": "Đà Nẵng",
    "mode": "family",
    "tags": ["biển đảo", "vui chơi giải trí", "nghỉ dưỡng"],
    "tag_weights": {
      "biển đảo": 1.0,
      "vui chơi giải trí": 2.0,
      "nghỉ dưỡng": 1.5
    },
    "budget": null,
    "duration": 3,
    "allergies": ["tôm", "cua"]
  }
}
```

`tags` có thể rỗng và `tag_weights` có thể là `{}`. Parser sử dụng quy tắc từ khóa đồng nghĩa, không gọi LLM. Hỗ trợ một số mẫu phủ định đơn giản, không hiểu mọi câu tự nhiên. Trọng số mặc định 1.0; các ưu tiên đặc biệt nằm trong `mode_config.py`. Không tự thêm tag vào kết quả chỉ vì mode có trọng số cho tag đó.

| Mode | Tag ưu tiên |
|---|---|
| solo | leo núi & trekking: 2.0; thiên nhiên, núi rừng: 1.5 |
| couple | ngắm hoàng hôn & bình minh: 2.0; nghỉ dưỡng, cà phê & trà: 1.5 |
| family | vui chơi giải trí: 2.0; nghỉ dưỡng, văn hóa - lịch sử: 1.5 |
| random | tất cả tag đã nhận diện: 1.0 |

### POST /api/input/preferences

Nhận lại Request gốc, xử lý Input ở Backend và tạo một document mới. HTTP 201 khi thành công:

```json
{
  "success": true,
  "message": "Preferences saved successfully",
  "data": {
    "preference_id": "507f1f77bcf86cd799439011"
  }
}
```

ID trên chỉ là ví dụ. MongoDB tạo ID thực tế. Không gửi Response của Validate thay cho Request gốc.

| Mã lỗi | Ý nghĩa |
|---|---|
| 422 | Dữ liệu không đúng Model hoặc tag không được hỗ trợ; detail có thể là chuỗi hoặc danh sách |
| 503 | Preferences API thiếu cấu hình MongoDB hoặc gặp PyMongoError |
| 404, 405, 5xx | Frontend có cơ chế xử lý lỗi endpoint, phương thức hoặc lỗi server |

Frontend cũng xử lý timeout, lỗi kết nối, JSON không hợp lệ và Response thiếu trường. Nếu lưu bị timeout, kiểm tra kết quả trong Database trước khi gửi lại để giảm nguy cơ trùng bản ghi.

## 5. MongoDB và UserPreferences

- Database: `get_set_n_go_db`.
- Collection hiện được API sử dụng: `User_Preferences_Test` (thử nghiệm).
- Trường lưu: `_id` (MongoDB), `destination`, `mode`, `interests` gốc, `tags` đã chuẩn hóa, `budget`, `duration`, `created_at` (UTC).
- Model hiện không lưu `allergies`, `tag_weights`, `user_text` hoặc `user_id`.
- Các hàm save/get/update tồn tại ở service; chỉ Save có endpoint và nút trên Preview. Chưa có xác thực tài khoản hoặc API đọc/cập nhật dành cho người dùng.
- Validate không tự lưu. Người dùng chủ động nhấn Lưu sở thích. Nút lưu bị khóa sau khi nhận ID trong cùng lần xác nhận; chưa chống trùng ở Database khi reload, xác nhận lại hoặc request mất phản hồi.
- Cấu hình Database cũ của nhóm đang có rủi ro URI ghi trực tiếp trong code và MongoClient bị đóng sau ping. Cần quản lý bí mật, thay thông tin xác thực nếu đã bị lộ, thống nhất cấu hình kết nối và collection sản phẩm trước khi triển khai. Không chỉnh `database.py` chung trong bản bàn giao này.

## 6. Hướng dẫn tích hợp với ứng dụng nhóm

Mốc đối chiếu: `ai_recommended` commit `699bad5`, `backend-food-place-schema` commit `0d64210`. Nhánh thứ hai có nhiều chức năng đã ghép hơn, nhưng chưa có xác nhận là phiên bản chính thức. Không thay toàn bộ app.py bằng Preview.

### Form và Input API

Trong `frontend/app.py` của nhánh tích hợp, sau khi nhóm đưa các file Module 1 vào cùng repository:

```python
from input_form import render_input_form
from input_api import validate_input_api, save_preferences_api, InputAPIError
from input_integration import build_recommendation_arguments, build_scheduler_context
from backend.config.tag_config import SUPPORTED_TAGS
```

Tái sử dụng `recommendation_destinations` (nhánh backend-food-place-schema) hoặc danh sách từ `load_destinations()` (nhánh ai_recommended). Thay vùng nhập liệu cũ, không thêm một sidebar thứ hai:

```python
with st.sidebar:
    submitted, payload = render_input_form(
        recommendation_destinations,
        sorted(SUPPORTED_TAGS)
    )
```

Khi submit hợp lệ, gọi `validate_input_api(payload)`, lấy `context = input_result["data"]`, xử lý InputAPIError và lưu Request gốc/Response vào Session State. Khi submit mới hoặc lỗi, đặt lại các kết quả phụ thuộc tương ứng để tránh dùng dữ liệu cũ. Tham khảo logic trạng thái và nút Lưu trong `input_preview.py`; chỉ gọi `save_preferences_api(confirmed_payload)` khi có xác nhận hợp lệ và người dùng nhấn lưu.

### Module 3 – Recommendation

Tái sử dụng `get_recommendations(destination, interests, mode)` của nhánh backend-food-place-schema:

```python
arguments = build_recommendation_arguments(context)
recommendation_result = get_recommendations(
    arguments["destination"],
    arguments["interests"],
    arguments["mode"]
)
```

Đây là đoạn minh họa tại nơi xử lý submit hợp lệ, cần bao quanh bằng xử lý `ValueError`/`InputAPIError` phù hợp và giữ nguyên phần hiển thị, kết quả, lịch sử của nhóm. API Recommendation hiện nhận `destination`, `interests`, `top_k`, `mode`; `interests` phải có ít nhất một tag. Truyền tags đã chuẩn hóa vào interests. Input API vẫn cho phép tags rỗng; chỉ chặn thao tác Recommendation khi không đủ tag. Không tự thêm tag giả.

Thuật toán Recommendation hiện đã dùng trọng số theo mode từ `mode_config.py` và có logic bổ sung sở thích theo mode; chưa nhận trực tiếp `tag_weights`. Cần thống nhất cấu hình, tránh áp dụng trọng số hai lần. Không tự sửa thuật toán của Người 3.

### Module 2 – Safety Pruning

`POST /api/restaurants/prune-safe` hiện nhận `destination`, `group_allergens`, `max_budget_per_person`, `group_size`.

Có thể dùng destination từ Module 1; cần thống nhất ánh xạ `allergies` sang danh mục `group_allergens` với Người 2. Không tự coi chuỗi nhập dị ứng là đã chuẩn hóa hoặc đã đảm bảo an toàn. Ngân sách chuyến đi không tương đương ngân sách mỗi người mỗi bữa; mode không cho biết số người. Giữ các trường riêng của Module 2, không suy đoán.

### Module 4 – Scheduler

`POST /api/scheduler/` hiện nhận `input_context`, `places`, `tv2_result`, `tv3_result`.

```python
input_context = build_scheduler_context(context)
```

Dictionary này có `destination`, `duration`, `tags`. Lấy context đã xác nhận tương ứng với kết quả Recommendation đang dùng để lập lịch. Giữ logic places, safe_dishes và nhà hàng đã chọn của nhóm. Không chuyển đổi tags qua HOBBY_TAGS cũ lần nữa.

### Các điểm cần rà soát sau merge

- Giữ phiên bản `routes/input.py` mới cùng các Model/config/service phụ thuộc; hai nhánh tham chiếu còn dùng Validate cũ chỉ echo Request. Đảm bảo Router được đăng ký một lần, không tạo FastAPI app mới thay app chung.
- Thống nhất đường dẫn import `backend.*` và kiểu import hiện có trên nhánh tích hợp; chạy từ thư mục gốc và kiểm tra tất cả Router.
- Chuyển nguồn tags cho Recommendation, Scheduler và lịch sử từ InputContextResponse phù hợp, không chỉ cập nhật tên biến `hobby` cũ.
- Xử lý `budget=None` ở `int(...)`, định dạng `:,` và các chức năng dùng ngân sách. Giữ khác biệt giữa ngân sách chưa xác định và 0. Kiểm tra giới hạn số ngày khi tích hợp Scheduler.
- Không xóa các tab, logic an toàn, lịch sử, bản đồ hoặc thuật toán của thành viên khác. Chọn nhánh tích hợp và giải quyết conflict cùng nhóm.
- Chốt collection chính thức, quản lý bí mật và cơ chế xác thực/quyền truy cập trước khi công khai chức năng ghi Database.

## 7. Kiểm thử và demo

```cmd
python -m unittest discover -s backend/tests -p "test_*.py" -v
```

Kết quả được người phụ trách xác nhận: 50/50 phương thức test tự động thành công (32 cũ + 7 Preferences + 8 Frontend API + 3 Integration). Đây là kết quả trên máy người phụ trách, không phải báo cáo CI hay độ bao phủ mã nguồn. Mock không thay thế kiểm thử Database thật hoặc toàn hệ thống.

File `manual_mongo_integration.py` kiểm tra Save/Get/Update thật và dọn đúng document do bài test tạo. File cũ đọc URI từ `backend.database`; cần xác nhận cấu hình được cấp quyền và an toàn trước khi chạy. Lần kiểm thử MongoDB thật trước đây và chức năng lưu trên Preview đã được xác nhận ở các bước trước; kết quả lần chạy lại cuối Ngày E chưa được xác nhận riêng trong trao đổi bàn giao.

Demo: nhập Request ví dụ ở mục 4, chọn family, biển đảo và vui chơi giải trí, không đặt ngân sách, nhập “Mình thích nghỉ ngơi”. Nhấn Xác nhận, kiểm tra 3 tags và trọng số 1.0/2.0/1.5, sau đó nhấn Lưu sở thích, quan sát HTTP 201 và Preference ID, đối chiếu đúng document trong collection thử nghiệm. Không hiển thị URI hoặc thông tin đăng nhập khi demo.

## 8. Trạng thái cuối

- Hoàn thành các thành phần Module 1 và bộ kiểm thử tự động trên nhánh frontend, theo tiến độ đã xác nhận.
- Chưa ghép vào app.py chung và chưa nghiệm thu API liên thông của toàn hệ thống; cần chọn phiên bản chung, thống nhất các điểm ở mục 6 và kiểm thử sau merge.
- Không mở rộng sang thuật toán hoặc chức năng riêng của các thành viên khác.
