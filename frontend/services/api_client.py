"""
MODULE CLIENT GIAO TIEP REST API
Chuyen trach ket noi va gui yeu cau tu Streamlit sang FastAPI Backend cho ca 4 module:
- Thanh vien 1: POST /api/input/validate, POST /api/input/preferences
- Thanh vien 2: POST /api/restaurants/prune-safe, GET /api/foods/by-destination/{destination}
- Thanh vien 3: GET /api/places/destinations, GET /api/places/, POST /api/places/recommend
- Thanh vien 4: POST /api/random-challenge/, POST /api/scheduler/, GET/POST /api/search-history/
"""
import os
import requests
from typing import Dict, Any, Optional, List
from urllib.parse import quote, quote_plus

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def _handle_request_error(err: Exception, timeout: int) -> str:
    """Chuan hoa thong bao loi mang tieng Viet ro rang cho giao dien."""
    if isinstance(err, requests.exceptions.ConnectionError):
        return (
            f"Không thể kết nối tới Backend ({BACKEND_BASE_URL}). "
            "Vui lòng kiểm tra xem Uvicorn đã được khởi động hay chưa."
        )
    if isinstance(err, requests.exceptions.Timeout):
        return f"Yêu cầu quá thời gian chờ ({timeout} giây). Vui lòng thử lại."
    return f"Lỗi kết nối ngoại lệ: {str(err)}"


def check_backend_connection(timeout: int = 2) -> bool:
    """
    Kiem tra nhanh xem Backend FastAPI co dang hoat dong hay khong.
    Tra ve True neu ket noi duoc, False neu server chua bat hoac loi mang.
    """
    try:
        res = requests.get(f"{BACKEND_BASE_URL}/", timeout=timeout)
        return res.status_code == 200
    except Exception:
        return False


def fetch_destinations(timeout: int = 5) -> Dict[str, Any]:
    """
    Lay danh sach toan bo tinh/thanh tu Backend (Thanh vien 3):
    GET /api/places/destinations
    """
    endpoint = f"{BACKEND_BASE_URL}/api/places/destinations"
    try:
        response = requests.get(endpoint, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", []),
                "error": None,
            }
        return {
            "success": False,
            "data": [],
            "error": f"Lỗi từ Backend (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": [],
            "error": _handle_request_error(e, timeout),
        }


def validate_travel_input(
    destination: str,
    mode: str,
    interests: List[str],
    budget: Optional[int],
    duration: int,
    allergies: List[str],
    user_text: str = "",
    timeout: int = 8,
) -> Dict[str, Any]:
    """
    Gui yeu cau kiem dinh du lieu dau vao (Thanh vien 1):
    POST /api/input/validate
    """
    endpoint = f"{BACKEND_BASE_URL}/api/input/validate"
    payload = {
        "destination": destination.strip(),
        "mode": mode,
        "interests": interests or [],
        "budget": budget,
        "duration": duration,
        "allergies": allergies or [],
        "user_text": user_text.strip() if user_text else "",
    }

    try:
        response = requests.post(endpoint, json=payload, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", {}),
                "message": res_json.get("message", "Dữ liệu đầu vào hợp lệ"),
                "error": None,
            }
        if response.status_code == 422:
            try:
                details = response.json().get("detail", [])
                msgs = [
                    f"{'.'.join(str(x) for x in d.get('loc', []))}: {d.get('msg', '')}"
                    for d in details
                    if isinstance(d, dict)
                ]
                err_msg = "; ".join(msgs) if msgs else response.text
            except Exception:
                err_msg = response.text
            return {
                "success": False,
                "data": None,
                "error": f"Dữ liệu đầu vào chưa hợp lệ (HTTP 422): {err_msg}",
            }
        return {
            "success": False,
            "data": None,
            "error": f"Lỗi kiểm định đầu vào (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": _handle_request_error(e, timeout),
        }


def fetch_safe_restaurants(
    destination: str,
    group_allergens: list,
    max_budget_per_person: Optional[int] = None,
    group_size: int = 1,
    timeout: int = 10,
) -> Dict[str, Any]:
    """
    Gui yeu cau loc nha hang an toan y te va ngan sach sang Backend (Thanh vien 2):
    POST /api/restaurants/prune-safe
    """
    endpoint = f"{BACKEND_BASE_URL}/api/restaurants/prune-safe"
    payload = {
        "destination": destination.strip(),
        "group_allergens": group_allergens or [],
        "max_budget_per_person": max_budget_per_person,
        "group_size": group_size,
    }

    try:
        response = requests.post(endpoint, json=payload, timeout=timeout)
        if response.status_code == 200:
            return {
                "success": True,
                "data": response.json(),
                "error": None,
            }
        return {
            "success": False,
            "data": None,
            "error": f"Lỗi từ Backend (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": _handle_request_error(e, timeout),
        }


def fetch_recommended_places(
    destination: str,
    interests: list,
    mode: str = "random",
    top_k: int = 6,
    timeout: int = 15,
) -> Dict[str, Any]:
    """
    Gui yeu cau goi y diem den tham quan (Thanh vien 3) sang Backend:
    POST /api/places/recommend
    """
    endpoint = f"{BACKEND_BASE_URL}/api/places/recommend"
    payload = {
        "destination": destination.strip(),
        "interests": interests or ["thiên nhiên"],
        "top_k": top_k,
        "mode": mode,
    }

    try:
        response = requests.post(endpoint, json=payload, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", []),
                "error": None,
            }
        return {
            "success": False,
            "data": [],
            "error": f"Lỗi từ Backend (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": [],
            "error": _handle_request_error(e, timeout),
        }


def fetch_places_by_destination(destination: str, timeout: int = 10) -> Dict[str, Any]:
    """
    Lay toan bo danh sach dia diem tai mot tinh/thanh (Thanh vien 3):
    GET /api/places/?destination=...
    """
    endpoint = f"{BACKEND_BASE_URL}/api/places/"
    try:
        response = requests.get(endpoint, params={"destination": destination.strip()}, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", []),
                "error": None,
            }
        return {
            "success": False,
            "data": [],
            "error": f"Lỗi từ Backend (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": [],
            "error": _handle_request_error(e, timeout),
        }


def fetch_foods_by_destination(destination: str, timeout: int = 10) -> Dict[str, Any]:
    """
    Lay danh sach mon an dac san dia phuong (CSDL Foods):
    GET /api/foods/by-destination/{destination}
    """
    clean_dest = quote(destination.strip(), safe="")
    endpoint = f"{BACKEND_BASE_URL}/api/foods/by-destination/{clean_dest}"
    try:
        response = requests.get(endpoint, timeout=timeout)
        if response.status_code == 200:
            return {
                "success": True,
                "data": response.json(),
                "error": None,
            }
        if response.status_code == 404:
            return {
                "success": True,
                "data": [],
                "error": None,
            }
        return {
            "success": False,
            "data": [],
            "error": f"Lỗi từ Backend (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": [],
            "error": _handle_request_error(e, timeout),
        }


def build_google_maps_url(name: str, destination: str = "", address: str = "") -> str:
    """Tao duong dan tim kiem dia diem / nha hang tren Google Maps."""
    parts = [p.strip() for p in (name, address, destination) if p and str(p).strip()]
    query = " ".join(parts) if parts else "Việt Nam"
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(query)}"


def save_user_preferences(
    destination: str,
    mode: str,
    interests: List[str],
    budget: Optional[int],
    duration: int,
    allergies: List[str],
    user_text: str = "",
    timeout: int = 8,
) -> Dict[str, Any]:
    """
    Luu so thich chuyen di vao MongoDB qua Module 1:
    POST /api/input/preferences
    """
    endpoint = f"{BACKEND_BASE_URL}/api/input/preferences"
    payload = {
        "destination": destination.strip(),
        "mode": mode,
        "interests": interests or [],
        "budget": budget,
        "duration": duration,
        "allergies": allergies or [],
        "user_text": user_text.strip() if user_text else "",
    }
    try:
        response = requests.post(endpoint, json=payload, timeout=timeout)
        if response.status_code in (200, 201):
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", {}),
                "message": res_json.get("message", "Preferences saved successfully"),
                "error": None,
            }
        return {
            "success": False,
            "data": None,
            "error": f"Lỗi lưu sở thích (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": _handle_request_error(e, timeout),
        }


def fetch_random_challenge(
    destination: Optional[str] = None,
    exclude_destination: Optional[str] = None,
    timeout: int = 15,
) -> Dict[str, Any]:
    """
    Goi tinh nang Random Challenge (Module 4):
    POST /api/random-challenge/ (khong truyen destination de Backend tu chon tinh ngau nhien toan quoc).
    """
    endpoint = f"{BACKEND_BASE_URL}/api/random-challenge/"
    payload: Dict[str, Any] = {}
    if destination and str(destination).strip():
        payload["destination"] = str(destination).strip()
    if exclude_destination and str(exclude_destination).strip():
        payload["exclude_destination"] = str(exclude_destination).strip()
    try:
        response = requests.post(endpoint, json=payload, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", {}),
                "destination": res_json.get("destination", destination),
                "total": res_json.get("total", 0),
                "error": None,
            }
        return {
            "success": False,
            "data": None,
            "error": f"Lỗi Random Challenge (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": _handle_request_error(e, timeout),
        }


def create_travel_schedule(
    input_context: Dict[str, Any],
    places: List[Dict[str, Any]],
    tv2_result: Optional[Any] = None,
    tv3_result: Optional[Any] = None,
    timeout: int = 15,
) -> Dict[str, Any]:
    """
    Tao lich trinh phan bo theo ngay qua Module 4 Scheduler:
    POST /api/scheduler/
    """
    endpoint = f"{BACKEND_BASE_URL}/api/scheduler/"
    payload = {
        "input_context": input_context,
        "places": places or [],
        "tv2_result": tv2_result if tv2_result is not None else {"safe_dishes": []},
        "tv3_result": tv3_result if tv3_result is not None else {"restaurants": []},
    }
    try:
        response = requests.post(endpoint, json=payload, timeout=timeout)
        if response.status_code == 200:
            return {
                "success": True,
                "data": response.json(),
                "error": None,
            }
        return {
            "success": False,
            "data": None,
            "error": f"Lỗi tạo lịch trình (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": _handle_request_error(e, timeout),
        }


def save_search_history(
    keyword: str,
    destination: Optional[str],
    search_type: str,
    request_data: Optional[Dict[str, Any]] = None,
    result_data: Any = None,
    timeout: int = 8,
) -> Dict[str, Any]:
    """
    Luu lich su tim kiem / lich trinh len MongoDB (Module 4):
    POST /api/search-history/
    """
    endpoint = f"{BACKEND_BASE_URL}/api/search-history/"
    payload = {
        "keyword": (keyword or destination or "TravelMate").strip(),
        "destination": destination,
        "search_type": search_type,
        "request_data": request_data or {},
        "result_data": result_data,
    }
    try:
        response = requests.post(endpoint, json=payload, timeout=timeout)
        if response.status_code in (200, 201):
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", {}),
                "error": None,
            }
        return {
            "success": False,
            "data": None,
            "error": f"Lỗi lưu lịch sử (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": _handle_request_error(e, timeout),
        }


def fetch_search_history(
    limit: int = 50,
    search_type: Optional[str] = None,
    timeout: int = 8,
) -> Dict[str, Any]:
    """
    Tai danh sach lich su tim kiem tu MongoDB (Module 4):
    GET /api/search-history/
    """
    endpoint = f"{BACKEND_BASE_URL}/api/search-history/"
    params: Dict[str, Any] = {"limit": limit}
    if search_type:
        params["search_type"] = search_type
    try:
        response = requests.get(endpoint, params=params, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data", []),
                "total": res_json.get("total", 0),
                "error": None,
            }
        return {
            "success": False,
            "data": [],
            "error": f"Lỗi tải lịch sử (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": [],
            "error": _handle_request_error(e, timeout),
        }


def fetch_search_history_detail(history_id: str, timeout: int = 8) -> Dict[str, Any]:
    """
    Lay chi tiet mot ban ghi lich su tu MongoDB (Module 4):
    GET /api/search-history/{history_id}
    """
    endpoint = f"{BACKEND_BASE_URL}/api/search-history/{quote(str(history_id), safe='')}"
    try:
        response = requests.get(endpoint, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            return {
                "success": True,
                "data": res_json.get("data"),
                "error": None,
            }
        return {
            "success": False,
            "data": None,
            "error": f"Lỗi tải chi tiết lịch sử (HTTP {response.status_code}): {response.text}",
        }
    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": _handle_request_error(e, timeout),
        }


if __name__ == "__main__":
    print("--- DANG THU NGHIEM MODULE API_CLIENT DOC LAP ---")
    is_alive = check_backend_connection()
    print(f"Trang thai Backend Server (Port 8000): {'DANG HOAT DONG' if is_alive else 'CHUA KHOI DONG'}")

    if is_alive:
        print("\nDang gui yeu cau thu nghiem toi /api/restaurants/prune-safe...")
        result = fetch_safe_restaurants(
            destination="Đà Nẵng",
            group_allergens=["tôm"],
            max_budget_per_person=150000,
            group_size=4,
        )
        if result["success"]:
            data = result["data"]
            print(f"[OK] Ket qua tra ve: {data.get('passed_count')}/{data.get('total_candidates')} quan vuot qua an toan.")
        else:
            print(f"[LOI]: {result['error']}")
    else:
        print("\n[NHAC NHO]: Hay khoi dong Backend bang lenh 'backend\\.venv\\Scripts\\uvicorn backend.main:app --port 8000 --reload'.")
