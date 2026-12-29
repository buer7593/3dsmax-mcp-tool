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
        client.send_command.return_value = {"result": '{"object":"Box001"}'}
        result = inspect_track_view("Box001", depth=9, filter="position", include_values=False)

        client.send_command.assert_called_once()
        call = client.send_command.call_args
        self.assertEqual(call.kwargs["cmd_type"], "native:inspect_track_view")
        self.assertEqual(json.loads(call.args[0]), {
            "name": "Box001", "depth": 6, "filter": "position", "include_values": False,
        })
        self.assertEqual(json.loads(result)["object"], "Box001")


if __name__ == "__main__":
    unittest.main()
