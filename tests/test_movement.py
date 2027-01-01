import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd


overlay = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'key-visualization.py'))
prepare = overlay['prepare_player_ticks']


class MovementTests(unittest.TestCase):
    def test_recorded_counter_strafe_and_release_override_velocity(self):
        ticks = prepare(pd.DataFrame({
            'tick': [3, 1, 2], 'velocity_X': 100, 'velocity_Y': 0, 'yaw': 0,
            'FORWARD': [False, True, False], 'BACK': [False, False, True],
            'LEFT': [None, True, False],
        }))
        self.assertEqual(ticks['FORWARD'].tolist(), [True, False, False])
        self.assertEqual(ticks['BACK'].tolist(), [False, True, False])
        self.assertEqual(ticks['LEFT'].tolist(), [True, False, False])

    def test_missing_buttons_use_view_relative_directions(self):
        ticks = prepare(pd.DataFrame({
            'tick': range(6), 'yaw': [0, 0, 90, 90, -90, 180],
            'velocity_X': [100, 0, -100, 100, 0, -100],
            'velocity_Y': [0, 100, 0, 0, 100, 100],
        }))
        for i, expected in enumerate([{'FORWARD'}, {'LEFT'}, {'LEFT'}, {'RIGHT'},
                                      {'BACK'}, {'FORWARD', 'RIGHT'}]):
            self.assertEqual({key for key in overlay['MOVEMENT_KEYS'] if ticks.at[i, key]},
                             expected)

    def test_static_buttons_ignore_drift_dead_players_and_respawns(self):
        ticks = prepare(pd.DataFrame({
            'tick': range(6), 'yaw': [0, 0, 0, 0, np.nan, 0],
            'velocity_X': [0, 1, 100, 50000, 100, 100], 'velocity_Y': 0,
            'is_alive': [True, True, False, True, True, True],
            'FORWARD': False, 'LEFT': False, 'BACK': False, 'RIGHT': False,
        }))
        self.assertEqual(ticks['FORWARD'].tolist(), [False] * 5 + [True])
        self.assertFalse(ticks[['LEFT', 'BACK', 'RIGHT']].any().any())

    def test_unavailable_view_angles_do_not_create_inputs(self):
        ticks = prepare(pd.DataFrame({
            'tick': [1, 2], 'yaw': None, 'velocity_X': 100, 'velocity_Y': 0,
        }))
        self.assertFalse(ticks[overlay['MOVEMENT_KEYS']].any().any())

    @patch('cv2.VideoWriter')
    def test_null_fields_do_not_freeze_overlay(self, writer):
        ticks = prepare(pd.DataFrame({
            'tick': [0, 1, 2], 'FORWARD': [True, None, False],
            'is_walking': [False, True, True], 'yaw': [0, np.nan, 0],
        }))
        overlay['generate_video_chunk'](ticks, 'unused.avi', 60)
        first, second = writer.return_value.write.call_args_list
        self.assertEqual(first.args[0][40, 120, 0], 255)
        self.assertEqual(second.args[0][40, 120, 0], 0)
        self.assertEqual(second.args[0][180, 30, 0], 255)


if __name__ == '__main__':
    unittest.main()
