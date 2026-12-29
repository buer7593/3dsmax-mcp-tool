import json
import unittest
from unittest.mock import patch

from src.tools.controllers import inspect_controller, inspect_track_view


class ControllerToolTests(unittest.TestCase):
    @patch("src.tools.controllers.client")
    def test_inspect_controller_forwards_the_track_path(self, client) -> None:
        client.native_available = True
        client.send_command.return_value = {"result": '{"controller":"Position_XYZ"}'}
        result = inspect_controller("Box001", "[#transform][#position]")

        client.send_command.assert_called_once()
        call = client.send_command.call_args
        self.assertEqual(call.kwargs["cmd_type"], "native:inspect_controller")
        self.assertEqual(json.loads(call.args[0]), {"name": "Box001", "param_path": "[#transform][#position]"})
        self.assertEqual(json.loads(result)["controller"], "Position_XYZ")

    @patch("src.tools.controllers.client")
    def test_inspect_track_view_bounds_depth_and_forwards_filters(self, client) -> None:
        client.native_available = True
        payload = {
            "object": "Box001",
            "rootTrackCount": 1,
            "tracks": [{
                "name": "transform", "path": "[#transform]", "controller": "PRS", "childCount": 1,
                "children": [{"name": "position", "path": "[#transform][#position]"}],
            }],
        }
        client.send_command.return_value = {"result": json.dumps(payload)}
        result = inspect_track_view("Box001", depth=9, filter="position", include_values=False)

        client.send_command.assert_called_once()
        call = client.send_command.call_args
        self.assertEqual(call.kwargs["cmd_type"], "native:inspect_track_view")
        self.assertEqual(json.loads(call.args[0]), {
            "name": "Box001", "depth": 6, "filter": "position", "include_values": False,
        })
        self.assertEqual(json.loads(result), payload)

        # No native bridge: the script transport must keep the same child tracks.
        client.reset_mock()
        client.native_available = False
        fallback = inspect_track_view("Box001", depth=9, filter="position", include_values=False)
        client.send_command.assert_called_once()
        script_call = client.send_command.call_args
        self.assertNotIn("cmd_type", script_call.kwargs)
        self.assertIn('getNodeByName "Box001"', script_call.args[0])
        self.assertIn('local filterStr = "position"', script_call.args[0])
        self.assertIn("local includeValues = false", script_call.args[0])
        self.assertEqual(json.loads(fallback), payload)


if __name__ == "__main__":
    unittest.main()
