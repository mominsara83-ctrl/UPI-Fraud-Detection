"""
Unit tests for the dashboard functionality
"""

import unittest
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app


class DashboardTestCase(unittest.TestCase):
    """Test cases for the dashboard functionality"""

    def setUp(self):
        """Set up test client"""
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()

    def test_dashboard_route(self):
        """Test that the dashboard route loads successfully"""
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        
    def test_dashboard_template_exists(self):
        """Test that the dashboard template exists"""
        template_path = os.path.join(self.app.template_folder, 'dashboard.html')
        self.assertTrue(os.path.exists(template_path))
        
    def test_static_files_exist(self):
        """Test that the dashboard static files exist"""
        css_path = os.path.join(self.app.static_folder, 'dashboard.css')
        js_path = os.path.join(self.app.static_folder, 'dashboard.js')
        
        self.assertTrue(os.path.exists(css_path))
        self.assertTrue(os.path.exists(js_path))


if __name__ == '__main__':
    unittest.main()