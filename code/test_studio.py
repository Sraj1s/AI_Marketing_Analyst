import io
import json
import unittest
from unittest.mock import patch
from agents import review
from experiments import wilson, propose
from forecast import backtest


class StudioTests(unittest.TestCase):
    def test_intervals(self):
        self.assertIsNone(wilson(0,0))
        self.assertEqual(wilson(0,10)[0],0)
        self.assertAlmostEqual(wilson(5,10)[0],23.659,places=2)

    def test_cost_and_time(self):
        r = dict(question="At least $20 of media per arm plus a one-time $12 setup fee.",
                 objective="net_value", as_of="2026-01-01", decision_deadline="2026-01-04",
                 secondary_metric="returns",secondary_operator="<=",secondary_limit_pct="8",success_event="order")
        d = dict(region="West", ad_id="a",ad_copy="Current")
        _, t = propose(r,d,51,[3],"")
        self.assertEqual(t["estimated_cost_usd"],52)
        self.assertFalse(t["affordable"])
        self.assertFalse(t["within_deadline"])

    def test_no_future_training(self):
        def case(date, outcome):
            m=dict(qualifying_outcomes=outcome,spend_usd=100,ad_variant_id="A",region="West",
                   channel="web",media=dict(kind="Image"))
            return dict(date=date,metrics=[m],brand="Acme",event="sale")
        rows = [case("2026-01-01",5) for _ in range(50)]+[case("2026-01-02",90),case("2026-01-02",100)]
        self.assertEqual(backtest(rows)["n"],2)
        self.assertEqual(rows[-1]["metrics"][0]["prediction"],5)
        self.assertNotIn("prediction",rows[0]["metrics"][0])

    @patch("agents.urllib.request.urlopen")
    def test_model_protocol(self, call):
        call.side_effect=lambda *args,**kwargs:io.BytesIO(b'{"message":{"content":"Review"},"eval_count":1}')
        case = dict.fromkeys(["id","brief","question","event","goal","date","deadline"],"example")
        case.update(metrics=[],budget=10,left=10,plan=[],tests=[],edits=[],refs=[])
        result = review(case,"mock")
        self.assertEqual(call.call_count,4)
        self.assertEqual(result["allocation"]["review"]["output_tokens"],1)
        payload = json.loads(call.call_args.args[0].data)
        self.assertEqual(len(json.loads(payload["messages"][1]["content"])["prior_reviews"]),3)
        self.assertEqual(case["left"],10)
