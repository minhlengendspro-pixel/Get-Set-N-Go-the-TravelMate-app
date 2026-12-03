import unittest
import requests
from unittest.mock import Mock, patch
from frontend.input_api import (
    INPUT_API_URL,
    PREFERENCES_API_URL,
    InputAPIError,
    validate_input_api,
    save_preferences_api
)

class TestFrontendInputAPI(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "destination": "Đà Nẵng",
            "mode": "family",
            "interests": ["biển đảo"],
            "budget": 3000000,
            "duration": 3,
            "allergies": [],
            "user_text": "Mình thích nghỉ ngơi"
        }
        self.validate_result = {
            "success": True,
            "message": "Input data is valid",
            "data": {
                "destination": "Đà Nẵng",
                "mode": "family",
                "tags": ["biển đảo", "nghỉ dưỡng"],
                "tag_weights": {
                    "biển đảo": 1.0,
                    "nghỉ dưỡng": 1.5
                },
                "budget": 3000000,
                "duration": 3,
                "allergies": []
            }
        }
        self.save_result = {
            "success": True,
            "message": "Preferences saved successfully",
            "data": {
                "preference_id": "507f1f77bcf86cd799439011"
            }
        }

    def create_fake_response(self, status_code, data):
        response = Mock()
        response.status_code = status_code
        response.json.return_value = data
        return response

    def test_validate_success(self):
        response = self.create_fake_response(
            200,
            self.validate_result
        )
        with patch(
            "frontend.input_api.requests.post",
            return_value=response
        ) as mock_post:
            result = validate_input_api(self.payload)
            self.assertEqual(result, self.validate_result)
            mock_post.assert_called_once_with(
                INPUT_API_URL,
                json=self.payload,
                timeout=10
            )

    def test_save_success(self):
        response = self.create_fake_response(
            201,
            self.save_result
        )
        with patch(
            "frontend.input_api.requests.post",
            return_value=response
        ) as mock_post:
            result = save_preferences_api(self.payload)
            self.assertEqual(result, self.save_result)
            mock_post.assert_called_once_with(
                PREFERENCES_API_URL,
                json=self.payload,
                timeout=10
            )

    def test_save_wrong_status(self):
        response = self.create_fake_response(
            200,
            self.save_result
        )
        with patch(
            "frontend.input_api.requests.post",
            return_value=response
        ):
            with self.assertRaises(InputAPIError):
                save_preferences_api(self.payload)

    def test_http_errors(self):
        status_codes = [404, 405, 500, 503]
        for status_code in status_codes:
            with self.subTest(status_code=status_code):
                response = self.create_fake_response(
                    status_code,
                    {}
                )
                with patch(
                    "frontend.input_api.requests.post",
                    return_value=response
                ):
                    with self.assertRaises(InputAPIError):
                        save_preferences_api(self.payload)

    def test_connection_errors(self):
        errors = [
            requests.exceptions.Timeout(),
            requests.exceptions.ConnectionError()
        ]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                with patch(
                    "frontend.input_api.requests.post",
                    side_effect=error
                ):
                    with self.assertRaises(InputAPIError):
                        validate_input_api(self.payload)

    def test_validation_error(self):
        details = [
            "Tag không hợp lệ",
            [
                {
                    "msg": "Số ngày không hợp lệ"
                }
            ]
        ]
        for detail in details:
            with self.subTest(detail=detail):
                response = self.create_fake_response(
                    422,
                    {"detail": detail}
                )
                with patch(
                    "frontend.input_api.requests.post",
                    return_value=response
                ):
                    with self.assertRaises(InputAPIError) as error:
                        validate_input_api(self.payload)
                    self.assertIn(
                        "Lỗi 422",
                        str(error.exception)
                    )

    def test_invalid_json(self):
        response = Mock()
        response.status_code = 200
        response.json.side_effect = ValueError(
            "JSON không hợp lệ"
        )
        with patch(
            "frontend.input_api.requests.post",
            return_value=response
        ):
            with self.assertRaises(InputAPIError):
                validate_input_api(self.payload)

    def test_invalid_response_structure(self):
        del self.validate_result["data"]["tag_weights"]
        del self.save_result["data"]["preference_id"]
        test_cases = [
            (200, self.validate_result, validate_input_api),
            (201, self.save_result, save_preferences_api)
        ]
        for status_code, data, api_function in test_cases:
            with self.subTest(status_code=status_code):
                response = self.create_fake_response(
                    status_code,
                    data
                )
                with patch(
                    "frontend.input_api.requests.post",
                    return_value=response
                ):
                    with self.assertRaises(InputAPIError):
                        api_function(self.payload)