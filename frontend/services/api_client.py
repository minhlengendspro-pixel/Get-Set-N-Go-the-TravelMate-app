"""
MODULE CLIENT GIAO TIEP REST API
Chuyen trach ket noi va gui yeu cau tu Streamlit sang FastAPI Backend cho ca 3 module:
- Thanh vien 1: POST /api/input/validate
- Thanh vien 2: POST /api/restaurants/prune-safe, GET /api/foods/by-destination/{destination}
- Thanh vien 3: GET /api/places/destinations, GET /api/places/, POST /api/places/recommend
"""
import requests
from typing import Dict, Any, Optional, List
from urllib.parse import quote

BACKEND_BASE_URL = "http://127.0.0.1:8000"


def _handle_request_error(err: Exception, timeout: int) -> str:
    """Chuan hoa thong bao loi mang tieng Viet ro rang cho giao dien."""
    if isinstance(err, requests.exceptions.ConnectionError):
        return (
            "Không thể kết nối tới Backend (Cổng 8000). "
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
