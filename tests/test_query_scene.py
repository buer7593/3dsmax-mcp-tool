import json
import unittest
from unittest.mock import MagicMock, patch

from src.tools._query_scene_core import dispatch_query_scene, run_overview
from src.tools.query_scene import query_scene


class QuerySceneTests(unittest.TestCase):
    def test_dispatch_rejects_unknown_action(self) -> None:
        client = MagicMock()
        payload = json.loads(dispatch_query_scene(client, "nope"))
        self.assertIn("error", payload)

    def test_overview_delegates_to_run_overview(self) -> None:
        with patch("src.tools.query_scene.dispatch_query_scene", return_value='{"objectCount":1}') as mocked:
            result = query_scene(action="overview", max_roots=10)
        self.assertEqual(result, '{"objectCount":1}')
        mocked.assert_called_once()
        self.assertEqual(mocked.call_args.args[1], "overview")

    def test_run_overview_forwards_nondefault_root_limit(self) -> None:
        client = MagicMock(native_available=True)
        client.send_command.return_value = {"result": '{"objectCount":2}'}
        result = run_overview(client, max_roots=25)
        client.send_command.assert_called_once()
        call = client.send_command.call_args
        self.assertEqual(call.kwargs["cmd_type"], "native:scene_snapshot")
        self.assertEqual(json.loads(call.args[0]), {"max_roots": 25})
        self.assertEqual(json.loads(result)["objectCount"], 2)


if __name__ == "__main__":
    unittest.main()
