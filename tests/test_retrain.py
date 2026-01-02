"""
Unit tests for the retrain script
"""

import unittest
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from retrain import get_next_model_version


class RetrainTestCase(unittest.TestCase):
    """Test cases for the retrain script"""

    def test_get_next_model_version(self):
        """Test getting the next model version"""
        # Test normal version increment
        self.assertEqual(get_next_model_version("1.0.0"), "1.0.1")
        self.assertEqual(get_next_model_version("2.5.3"), "2.5.4")
        self.assertEqual(get_next_model_version("10.20.30"), "10.20.31")
        
    def test_manual_retrain_trigger(self):
        """Test manual retrain trigger function"""
        # This is a basic test to ensure the function exists
        from retrain import manual_retrain_trigger
        self.assertTrue(callable(manual_retrain_trigger))


if __name__ == '__main__':
    unittest.main()