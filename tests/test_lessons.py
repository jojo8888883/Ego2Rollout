import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "optional NumPy training example")
class TrainingDataTest(unittest.TestCase):
    def test_alignment_and_first_label(self):
        import numpy as np
        from ego2rollout.lessons import DATA, load_pair

        pair = load_pair()
        for k, first, total in (("early", 0, 89), ("after", 13, 101)):
            batch = pair[k]
            self.assertEqual(batch["target"].shape, (total, 10, 7))
            with np.load(DATA / f"teacher_{k}.npz", allow_pickle=False) as episode:
                np.testing.assert_array_equal(batch["views"][0], episode["views"][first])
                np.testing.assert_array_equal(batch["target"][0], episode["action"][first:first+10])
                np.testing.assert_array_equal(batch["target"][-1], episode["action"][-10:])

    def test_rejects_non_teacher_actions_inside_target(self):
        import numpy as np
        from ego2rollout.lessons import DATA, aligned_examples

        with np.load(DATA / "teacher_after.npz", allow_pickle=False) as episode:
            bad = dict(episode)
        bad["teacher"][-5] = False
        with self.assertRaises(ValueError):
            aligned_examples(**bad)

    def test_six_training_schedules(self):
        from ego2rollout.sampling import verify

        self.assertEqual(verify(), 6)


@unittest.skipUnless(all(find_spec(s) for s in ("numpy", "torch", "scipy")),
                     "optional PyTorch policy architecture")
class PolicyShapeTest(unittest.TestCase):
    def test_observation_and_action_shapes(self):
        import torch
        from ego2rollout.lessons import load_pair
        from ego2rollout.policy import CompactPolicy, arm_features

        batch = load_pair()["after"]
        state = arm_features(batch["state"])
        self.assertEqual(state.shape, (101, 14))
        # Metadata-only tensors check dimensions without running learned weights.
        with torch.device("meta"):
            model = CompactPolicy()
            result = model(torch.empty(state.shape), torch.empty(batch["views"].shape))
            self.assertEqual(result.shape, batch["target"].shape)
            self.assertEqual(sum(p.numel() for p in model.parameters()), 197350)

    def test_gripper_weight_is_applied_before_squaring(self):
        import torch
        from ego2rollout.policy import imitation_loss

        prediction = torch.zeros(2, 10, 7)
        target = torch.zeros_like(prediction)
        target[:, :, -1] = 1.0
        self.assertAlmostEqual(imitation_loss(prediction, target).item(), 0.32 ** 2 / 7)
