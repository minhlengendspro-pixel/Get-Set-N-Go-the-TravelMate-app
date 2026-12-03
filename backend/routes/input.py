import os
from fastapi import APIRouter, HTTPException
from backend.models.input_context import (
    InputContextRequest,
    InputContextResponse
)
from backend.services.tag_parser import extract_tags
from backend.services.input_score import calculate_tag_weights
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from backend.services.user_preferences_service import (
    build_preferences,
    save_preferences
)

router = APIRouter()

@router.post("/api/input/validate")
def validate_input(request: InputContextRequest):
    try:
        tags = extract_tags(
            request.interests,
            request.user_text
        )
        tag_weights = calculate_tag_weights(
            request.mode,
            tags
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    response = InputContextResponse(
        destination=request.destination,
        mode=request.mode,
        tags=tags,
        tag_weights=tag_weights,
        budget=request.budget,
        duration=request.duration,
        allergies=request.allergies
    )
    return {
        "success": True,
        "message": "Input data is valid",
        "data": response.model_dump()
        }

@router.post("/api/input/preferences", status_code=201) # 201: Created- thành công và có tài nguyên được tạo ra 
def create_preferences(request: InputContextRequest):
    result = validate_input(request)
    context = InputContextResponse.model_validate(
        result["data"]
    )
    preferences = build_preferences(
        request,
        context
    )
    if "TRAVELMATE_MONGO_URI" in os.environ:
        uri = os.environ.get("TRAVELMATE_MONGO_URI")
    else:
        uri = os.getenv("MONGO_URI")
    if not uri:
        raise HTTPException(
            status_code = 503,
            detail= "Chưa kết nối cấu hình MongoDB"
        )
    db_name = os.getenv("DATABASE_NAME", "get_set_n_go_db")
    collection_name = os.getenv("PREFERENCES_COLLECTION", "User_Preferences_Test")
    try:
        # Sử dụng with để đóng MongoClient tự động sau khi thoát khỏi khối
        with MongoClient(
            uri,
            serverSelectionTimeoutMS=5000
        ) as client:
            db = client[db_name]
            collection = db[collection_name]
            preference_id = save_preferences(
                preferences,
                collection
            )
    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Không thể lưu sở thích vào MongoDB."
        )
    return {
        "success": True,
        "message": "Preferences saved successfully",
        "data": {
            "preference_id": preference_id
        }
    }