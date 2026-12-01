import unittest

import numpy as np

from embedding import embed_tokens


class EmbeddingTests(unittest.TestCase):
    def setUp(self):
        self.wte = np.array([[1, 2], [3, 4], [5, 6]], dtype=np.float32)
        self.wpe = np.array([[0, 0], [10, 20], [30, 40]], dtype=np.float32)

    def test_hand_calculated_values_and_repeated_token(self):
        actual = embed_tokens(np.array([2, 0, 2]), self.wte, self.wpe)
        np.testing.assert_array_equal(actual, [[5, 6], [11, 22], [35, 46]])
        self.assertEqual(actual.dtype, np.float32)

    def test_prefix_is_unchanged_when_a_token_is_appended(self):
        short = embed_tokens(np.array([2, 0]), self.wte, self.wpe)
        longer = embed_tokens(np.array([2, 0, 1]), self.wte, self.wpe)
        np.testing.assert_array_equal(short, longer[:2])

    def test_rejects_invalid_ids_and_shapes(self):
        for ids in ([-1], [3], [], [[1]], [0, 1, 2, 0]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                embed_tokens(np.array(ids), self.wte, self.wpe)
        with self.assertRaises(TypeError):
            embed_tokens(np.array([1.5]), self.wte, self.wpe)
        with self.assertRaises(ValueError):
            embed_tokens(np.array([0]), self.wte, self.wpe[:, :1])


if __name__ == "__main__":
    unittest.main()
