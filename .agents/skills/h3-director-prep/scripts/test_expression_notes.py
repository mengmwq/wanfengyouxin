import unittest
from check_h3_prompt import expression_notes


class ExpressionNotes(unittest.TestCase):
    def test_empty_room(self):
        self.assertFalse(expression_notes(dict(retention_analysis="Keep the door and cabinet.")))

    def test_missing_motion(self):
        self.assertTrue(expression_notes(dict(subject_definitions="Preserve facial identity.")))

    def test_natural_performance(self):
        self.assertFalse(expression_notes(dict(retention_analysis="Preserve facial identity while allowing natural blinking and gaze shifts.")))

    def test_fixed_expression(self):
        self.assertTrue(expression_notes(dict(retention_analysis="Lock the facial expression and gaze.")))
