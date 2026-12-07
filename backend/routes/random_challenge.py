
import random
import unicodedata
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.services.place_data import get_all_destinations, get_places_by_destination
from backend.services.random_challenge import get_available_tags, run_random_challenge


router = APIRouter(
    prefix="/api/random-challenge",
    tags=["Random Challenge"]
)


class RandomChallengeRequest(BaseModel):
    destination: Optional[str] = None
    exclude_destination: Optional[str] = None


def _norm_dest_key(name: Optional[str]) -> str:
    if not name:
        return ""
    return unicodedata.normalize("NFC", str(name)).strip().casefold()


def _pick_random_eligible_destination(exclude_destination: Optional[str] = None):
    """Chon ngau nhien 1 tinh/thanh hop le (>= 2 tag hop le) tren pham vi toan quoc."""
    all_destinations = get_all_destinations()
    # Loai ban ghi khong dau trung lap "Quang Ninh" de tranh loi 0 tag
    candidates = [
        d for d in all_destinations
        if _norm_dest_key(d) and _norm_dest_key(d) != "quang ninh"
    ]
    if not candidates:
        return None, []

    exclude_key = _norm_dest_key(exclude_destination)
    primary_pool = [d for d in candidates if not exclude_key or _norm_dest_key(d) != exclude_key]
    fallback_pool = [d for d in candidates if exclude_key and _norm_dest_key(d) == exclude_key]

    random.shuffle(primary_pool)
    ordered_pool = primary_pool + fallback_pool

    for dest_name in ordered_pool:
        places = get_places_by_destination(dest_name)
        if not places:
            continue
        if len(get_available_tags(places)) >= 2:
            return dest_name, places

    return None, []


@router.post("/")
def generate_random_challenge(
    request: Optional[RandomChallengeRequest] = None
):
    try:
        raw_dest = (request.destination or "").strip() if request and request.destination else ""
        exclude_dest = (request.exclude_destination or "").strip() if request and request.exclude_destination else ""

        if not raw_dest or raw_dest.casefold() in {"random", "auto", "any", "toan quoc"}:
            picked_dest, places = _pick_random_eligible_destination(exclude_destination=exclude_dest or None)
            if not picked_dest or not places:
                raise HTTPException(
                    status_code=404,
                    detail="Không tìm thấy tỉnh/thành phố đủ điều kiện để quay thử thách ngẫu nhiên"
                )
            chosen_destination = picked_dest
        else:
            places = get_places_by_destination(raw_dest)
            if not places:
                raise HTTPException(
                    status_code=404,
                    detail="Không tìm thấy địa điểm phù hợp"
                )
            chosen_destination = raw_dest

        # Chạy thuật toán Random Challenge
        result = run_random_challenge(places)

        # Trả kết quả cho frontend
        return {
            "success": True,
            "destination": chosen_destination,
            "total": len(result["places"]),
            "data": {
                "tags": result["tags"],
                "fitness": result["fitness"],
                "places": result["places"]
            }
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print(f"Random Challenge API error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Lỗi khi thực hiện Random Challenge"
        )
