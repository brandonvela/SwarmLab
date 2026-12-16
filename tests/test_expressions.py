from unittest import TestCase
from unittest.mock import Mock

from swarmlab.expressions import run


class ExpressionTests(TestCase):
    def test_failed_draft_is_hidden_during_retry(self):
        agent = Mock(side_effect=[dict(expression="42"), dict(expression="x<5000?599:0")])
        result = run("shipping", agent)
        self.assertNotIn("4999", str(agent.call_args_list))
        self.assertNotIn("42", agent.call_args.args[0])
        self.assertTrue(all(row["pass"] for row in result["review"]["hidden"]))

    def test_review_checks_boundary_after_visible_pass(self):
        agent = Mock(side_effect=[dict(expression="x<=5000?599:0") for _ in range(2)])
        result = run("shipping", agent)
        self.assertIn("x<=5000", agent.call_args.args[0])
        self.assertEqual(sum(not row["pass"] for row in result["review"]["hidden"]), 1)
