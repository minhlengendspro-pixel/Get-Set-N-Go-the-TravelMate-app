import os
import unittest
from unittest.mock import patch
from bson import ObjectId
from pymongo.errors import PyMongoError
from fastapi.testclient import TestClient
from backend.main import app
from backend.models.input_context import (
    InputContextRequest,
    InputContextResponse
)
from backend.services.user_preferences_service import (
    build_preferences
)

class TestPreferencesAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.payload = {
            "destination": "Đà Nẵng",
            "mode": "family",
            "interests": ["biển đảo"],
            "budget": 3000000,
            "duration": 3,
            "allergies": [],
            "user_text": "Mình thích nghỉ ngơi"
        }

    def test_create_preferences_success(self):
        document_id = ObjectId()
        with patch.dict(
            os.environ,
            {"TRAVELMATE_MONGO_URI": "mongodb://test"}
        ):
            with patch(
                "backend.routes.input.MongoClient"
            ) as mock_mongo:
                mock_client = (
                    mock_mongo.return_value.__enter__.return_value
                )
                collection = mock_client["get_set_n_go_db"]["User_Preferences_Test"]
                collection.insert_one.return_value.inserted_id = (
                    document_id
                )
                response = self.client.post(
                    "/api/input/preferences",
                    json=self.payload
                )
                self.assertEqual(response.status_code, 201)
                result = response.json()
                self.assertTrue(result["success"])
                self.assertEqual(
                    result["data"]["preference_id"],
                    str(document_id)
                )
                collection.insert_one.assert_called_once()
                document = collection.insert_one.call_args.args[0]
                self.assertEqual(
                    document["interests"],
                    ["biển đảo"]
                )
                self.assertIn("nghỉ dưỡng", document["tags"])
                self.assertEqual(document["budget"], 3000000)

    def test_invalid_duration(self):
        self.payload["duration"] = 31
        with patch(
            "backend.routes.input.MongoClient"
        ) as mock_mongo:
            response = self.client.post(
                "/api/input/preferences",
                json=self.payload
            )
            self.assertEqual(response.status_code, 422)
            mock_mongo.assert_not_called()

    def test_invalid_tag(self):
        self.payload["interests"] = ["abc"]
        with patch(
            "backend.routes.input.MongoClient"
        ) as mock_mongo:
            response = self.client.post(
                "/api/input/preferences",
                json=self.payload
            )
            self.assertEqual(response.status_code, 422)
            mock_mongo.assert_not_called()

    def test_missing_mongo_uri(self):
        with patch.dict(
            os.environ,
            {"TRAVELMATE_MONGO_URI": ""}
        ):
            with patch(
                "backend.routes.input.MongoClient"
            ) as mock_mongo:
                response = self.client.post(
                    "/api/input/preferences",
                    json=self.payload
                )
                self.assertEqual(response.status_code, 503)
                mock_mongo.assert_not_called()

    def test_database_error(self):
        with patch.dict(
            os.environ,
            {"TRAVELMATE_MONGO_URI": "mongodb://test"}
        ):
            with patch(
                "backend.routes.input.MongoClient"
            ) as mock_mongo:
                mock_client = (
                    mock_mongo.return_value.__enter__.return_value
                )
                collection = mock_client["get_set_n_go_db"]["User_Preferences_Test"]
                collection.insert_one.side_effect = PyMongoError(
                    "Lỗi lưu Database"
                )
                response = self.client.post(
                    "/api/input/preferences",
                    json=self.payload
                )
                self.assertEqual(response.status_code, 503)
                collection.insert_one.assert_called_once()

    def test_build_preferences_empty(self):
        request = InputContextRequest(
            destination="Hà Nội",
            mode="random",
            interests=[],
            budget=None,
            duration=1,
            allergies=[],
            user_text=""
        )
        context = InputContextResponse(
            destination="Hà Nội",
            mode="random",
            tags=[],
            tag_weights={},
            budget=None,
            duration=1,
            allergies=[]
        )
        preferences = build_preferences(
            request,
            context
        )
        self.assertEqual(preferences.interests, [])
        self.assertEqual(preferences.tags, [])
        self.assertIsNone(preferences.budget)
        self.assertIsNotNone(preferences.created_at)

    def test_validate_does_not_save(self):
        with patch(
            "backend.routes.input.MongoClient"
        ) as mock_mongo:
            response = self.client.post(
                "/api/input/validate",
                json=self.payload
            )
            self.assertEqual(response.status_code, 200)
            mock_mongo.assert_not_called()