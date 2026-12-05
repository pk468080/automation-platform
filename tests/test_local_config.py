import unittest
from research.local_config import LocalTestConfig

class LocalConfigTests(unittest.TestCase):
    def test_defaults(self):
        config = LocalTestConfig("example")
        self.assertEqual(config.environment, "offline_local")
        self.assertEqual(config.sessions, 1)

    def test_custom_settings(self):
        config = LocalTestConfig("test", 100, 5, 180, "headless")
        self.assertEqual(config.concurrency, 5)
        self.assertEqual(config.duration_seconds, 180)

    def test_invalid_settings(self):
        for settings in (
            {"keyword": ""},
            {"sessions": 0},
            {"sessions": 5001},
            {"sessions": True},
            {"concurrency": 6},
            {"sessions": 1, "concurrency": 2},
            {"duration_seconds": 0},
            {"browser_mode": "invalid"},
        ):
            with self.subTest(settings=settings):
                with self.assertRaises(ValueError):
                    LocalTestConfig(**({"keyword": "test"} | settings))

if __name__ == "__main__":
    unittest.main()
