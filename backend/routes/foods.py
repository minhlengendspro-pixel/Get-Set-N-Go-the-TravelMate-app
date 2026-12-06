import re
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from pymongo.errors import PyMongoError
from backend.database import db
from backend.models.schemas import FoodSchema

router = APIRouter(prefix="/api/foods", tags=["Foods"])


@router.get("/", response_model=List[FoodSchema])
def get_all_foods(
    destination: Optional[str] = Query(None, description="Lọc theo tỉnh/thành phố"),
    food_type: Optional[str] = Query(None, description="Lọc theo phân loại món ăn"),
    tag: Optional[str] = Query(None, description="Lọc theo từ khóa tag"),
    limit: int = Query(50, ge=1, le=300, description="Số lượng món tối đa trả về"),
    skip: int = Query(0, ge=0, description="Số lượng bản ghi bỏ qua (phân trang)")
):
    """
    Lấy danh sách món ăn, hỗ trợ lọc đa tiêu chí theo tỉnh/thành, thể loại, hoặc tag.
    """
    query = {}
    if destination and destination.strip():
        query["destination"] = {"$regex": f"^{re.escape(destination.strip())}$", "$options": "i"}
    if food_type and food_type.strip():
        query["food_type"] = food_type.strip()
    if tag and tag.strip():
        query["tags"] = {"$in": [tag.strip().lower()]}

    try:
        foods = list(db.Foods.find(query, {"_id": 0}).skip(skip).limit(limit))
        return foods
    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Không thể kết nối cơ sở dữ liệu món ăn"
        )


@router.get("/by-destination/{destination}", response_model=List[FoodSchema])
def get_foods_by_destination(destination: str):
    """
    Lấy toàn bộ danh sách món ăn đặc trưng của một tỉnh/thành phố cụ thể.
    """
    clean_dest = destination.strip()
    if not clean_dest:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy món ăn nào cho tỉnh/thành ''"
        )
    try:
        foods = list(db.Foods.find(
            {"destination": {"$regex": f"^{re.escape(clean_dest)}$", "$options": "i"}},
            {"_id": 0}
        ))
    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Không thể kết nối cơ sở dữ liệu món ăn"
        )
    if not foods:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy món ăn nào cho tỉnh/thành '{clean_dest}'"
        )
    return foods


@router.get("/destinations", response_model=List[dict])
def get_food_destinations():
    """
    Liệt kê danh sách tất cả các tỉnh/thành đã có dữ liệu món ăn kèm số lượng món.
    """
    pipeline = [
        {"$group": {"_id": "$destination", "food_count": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
        {"$project": {"destination": "$_id", "food_count": 1, "_id": 0}}
    ]
    try:
        return list(db.Foods.aggregate(pipeline))
    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Không thể kết nối cơ sở dữ liệu món ăn"
        )


@router.get("/{food_id}", response_model=FoodSchema)
def get_food_by_id(food_id: str):
    """
    Lấy thông tin chi tiết một món ăn cụ thể theo mã ID (ví dụ: F001).
    """
    try:
        food = db.Foods.find_one({"id": food_id.strip().upper()}, {"_id": 0})
    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Không thể kết nối cơ sở dữ liệu món ăn"
        )
    if not food:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy món ăn với ID '{food_id}'"
        )
    return food
