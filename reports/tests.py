from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import numpy as np
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from . import charts


class ChartTests(SimpleTestCase):
    def test_empty_and_filled_chart_generation(self):
        for totals, hours in [({}, []), ({'Samosa': 3, 'Tea': 9, 'Coffee': 4}, [9, 10, 10, 13])]:
            with TemporaryDirectory() as folder:
                filenames = charts.generate_charts(totals, hours, Path(folder))
                for filename in filenames:
                    content = (Path(folder) / filename).read_bytes()
                    self.assertTrue(content.startswith(b'\x89PNG\r\n\x1a\n'))
                    self.assertGreater(len(content), 1000)

    def test_numpy_hour_category_matrix(self):
        categories, matrix, peak, avg = charts.hour_category_matrix([
            (10, 'Snacks', 2), (10, 'Drinks', 3), (12, 'Snacks', 1),
        ])
        self.assertIsInstance(matrix, np.ndarray)
        self.assertEqual(categories, ['Drinks', 'Snacks'])
        self.assertEqual(matrix.shape, (24, 2))
        self.assertEqual(matrix[10].tolist(), [3, 2])
        self.assertEqual(peak, 10)
        self.assertAlmostEqual(avg, 6 / 24)

    def test_matrix_empty(self):
        categories, matrix, peak, avg = charts.hour_category_matrix([])
        self.assertEqual(categories, [])
        self.assertEqual(matrix.shape, (24, 0))
        self.assertIsNone(peak)
        self.assertEqual(avg, 0)


class ReportViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.manager = User.objects.create_user(username='manager', is_staff=True, is_superuser=True)
        self.staff = User.objects.create_user(username='staff', is_staff=True)

    @mock.patch('reports.views.charts.generate_charts')
    def test_dashboard_handles_member2_not_yet_integrated(self, generate):
        self.client.force_login(self.manager)
        with mock.patch('reports.views.charts.report_data', return_value=({}, [], [], False)):
            response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'awaiting Member 2')
        generate.assert_called_once_with({}, [])

    @mock.patch('reports.views.charts.generate_charts')
    def test_dashboard_filled_data_and_csv(self, generate):
        self.client.force_login(self.manager)
        data = ({'Tea': 5}, [10, 10], [(10, 'Beverages', 5)], True)
        with mock.patch('reports.views.charts.report_data', return_value=data):
            response = self.client.get(reverse('dashboard'))
            export = self.client.get(reverse('export_csv'))
        self.assertContains(response, '10:00')
        self.assertEqual(response.context['portions'], 5)
        self.assertContains(export, 'Tea,5')

    def test_staff_cannot_open_reports(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)
        self.assertEqual(self.client.get(reverse('export_csv')).status_code, 302)
