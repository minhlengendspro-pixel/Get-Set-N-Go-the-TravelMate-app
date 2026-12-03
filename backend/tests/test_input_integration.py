import unittest
from frontend.input_integration import (
    build_recommendation_arguments,
    build_scheduler_context
)

class TestInputIntegration(unittest.TestCase):
    def setUp(self):
        self.context = {
            "destination": "Đà Nẵng",
            "mode": "family",
            "tags": ["biển đảo", "nghỉ dưỡng"],
            "tag_weights": {
                "biển đảo": 1.0,
                "nghỉ dưỡng": 1.5
            },
            "budget": None,
            "duration": 3,
            "allergies": []
        }

    def test_valid_context(self):
        arguments = build_recommendation_arguments(
            self.context
        )
        scheduler_context = build_scheduler_context(
            self.context
        )
        self.assertEqual(
            arguments,
            {
                "destination": "Đà Nẵng",
                "interests": ["biển đảo", "nghỉ dưỡng"],
                "mode": "family"
            }
        )
        self.assertEqual(
            scheduler_context,
            {
                "destination": "Đà Nẵng",
                "duration": 3,
                "tags": ["biển đảo", "nghỉ dưỡng"]
            }
        )

    def test_empty_tags(self):
        self.context["tags"] = []
        with self.assertRaises(ValueError):
            build_recommendation_arguments(
                self.context
            )
        scheduler_context = build_scheduler_context(
            self.context
        )
        self.assertEqual(scheduler_context["tags"], [])

    def test_empty_destination(self):
        self.context["destination"] = "   "
        with self.assertRaises(ValueError):
            build_recommendation_arguments(
                self.context
            )