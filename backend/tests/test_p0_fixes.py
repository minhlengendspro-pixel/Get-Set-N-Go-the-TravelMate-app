import re
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from pymongo.errors import PyMongoError

from backend.main import app
from backend.services.hard_pruning import prune_restaurants
from backend.services.place_recommendation import recommend_places


class TestP0Fixes(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_p0_1_manual_mongo_integration_imports(self):
        import backend.tests.manual_mongo_integration as manual_mod

        self.assertTrue(hasattr(manual_mod, "uri"))
        self.assertTrue(bool(manual_mod.uri))

    def test_p0_2_foods_regex_escaped_and_whitespace_handled(self):
        mock_cursor = MagicMock()
        mock_cursor.skip.return_value.limit.return_value = []

        with patch("backend.routes.foods.db") as mock_db:
            mock_db.Foods.find.return_value = mock_cursor

            r1 = self.client.get("/api/foods/", params={"destination": "Hà Nội (Thủ đô)"})
            self.assertEqual(r1.status_code, 200)
            query1 = mock_db.Foods.find.call_args_list[-1].args[0]
            self.assertEqual(
                query1["destination"]["$regex"],
                f"^{re.escape('Hà Nội (Thủ đô)')}$",
            )

            r2 = self.client.get("/api/foods/", params={"destination": "   "})
            self.assertEqual(r2.status_code, 200)
            query2 = mock_db.Foods.find.call_args_list[-1].args[0]
            self.assertNotIn("destination", query2)

            mock_db.Foods.find.return_value = []
            r3 = self.client.get("/api/foods/by-destination/.*")
            self.assertEqual(r3.status_code, 404)
            query3 = mock_db.Foods.find.call_args_list[-1].args[0]
            self.assertEqual(
                query3["destination"]["$regex"],
                f"^{re.escape('.*')}$",
            )

            r4 = self.client.get("/api/foods/by-destination/   ")
            self.assertEqual(r4.status_code, 404)

    def test_p0_2_foods_db_error_returns_503(self):
        with patch("backend.routes.foods.db") as mock_db:
            mock_db.Foods.find.side_effect = PyMongoError("Atlas timeout")
            res = self.client.get("/api/foods/", params={"destination": "Đà Nẵng"})
            self.assertEqual(res.status_code, 503)

    def test_p0_3_3_negative_budget_returns_422(self):
        res = self.client.post(
            "/api/restaurants/prune-safe",
            json={
                "destination": "Đà Nẵng",
                "group_allergens": ["tôm"],
                "max_budget_per_person": -50000,
                "group_size": 4,
            },
        )
        self.assertEqual(res.status_code, 422)

    def test_p0_3_4_db_error_separation(self):
        class FailingCollection:
            def find(self, *args, **kwargs):
                raise PyMongoError("Connection lost")

        res_offline = prune_restaurants(
            {"destination": "Đà Nẵng", "group_allergens": []},
            collection=FailingCollection(),
        )
        self.assertEqual(res_offline["total_candidates"], 0)
        self.assertEqual(res_offline["safe_restaurants"], [])

        with patch(
            "backend.routes.restaurants.prune_restaurants",
            side_effect=PyMongoError("Connection lost"),
        ) as mock_prune:
            res_api = self.client.post(
                "/api/restaurants/prune-safe",
                json={"destination": "Đà Nẵng", "group_allergens": []},
            )
            self.assertEqual(res_api.status_code, 503)
            mock_prune.assert_called_once()

        with self.assertRaises(PyMongoError):
            prune_restaurants(
                {"destination": "Đà Nẵng", "group_allergens": []},
                collection=FailingCollection(),
                raise_on_db_error=True,
            )

    def test_p0_4_recommend_preserves_coordinates(self):
        results = recommend_places(
            destination="Đà Nẵng",
            interests=["biển đảo"],
            places=[
                {
                    "id": "P214",
                    "name": "Bãi biển Mỹ Khê",
                    "destination": "Đà Nẵng",
                    "tags": ["biển đảo", "thiên nhiên"],
                    "rating": 4.8,
                    "latitude": 16.0592,
                    "longitude": 108.2471,
                }
            ],
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["latitude"], 16.0592)
        self.assertEqual(results[0]["longitude"], 108.2471)


if __name__ == "__main__":
    unittest.main(verbosity=2)
