"""Smoke-test Streamlit pages without a browser or real user data."""
import os
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from streamlit.runtime.caching import cache_resource

class TestDashboard(unittest.TestCase):
    def test_pages_and_live_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ,{"FINTRACK_DB":os.path.join(tmp,"ui.db")}):
                cache_resource.clear()
                app=AppTest.from_file(os.path.join(os.path.dirname(__file__),"..","app.py"),default_timeout=30).run()
                self.assertFalse(app.exception)
                app.text_input[0].set_value("demo_alice")
                app.text_input[1].set_value("DemoOnly123!")
                app.button[0].click().run()
                self.assertFalse(app.exception)
                self.assertTrue(any("35,500.00" in block.value for block in app.markdown))
                self.assertTrue(any("CUMULATIVE CASH FLOW" in block.value for block in app.markdown))
                for page in ["Transactions","Categories","Budgets","Reports"]:
                    app.sidebar.radio[0].set_value(page).run()
                    self.assertFalse(app.exception,page)
                app.sidebar.radio[0].set_value("Transactions").run()
                app.number_input[0].set_value(1234.0)
                next(b for b in app.button if b.label=="Add transaction").click().run()
                self.assertFalse(app.exception)
                app.sidebar.radio[0].set_value("Overview").run()
                self.assertTrue(any("36,734.00" in block.value for block in app.markdown))
                budget = next(item for item in app.selectbox if item.label=="Budget")
                transport = next(value for value in budget.options if value.startswith("Transport"))
                budget.select_index(budget.options.index(transport))
                next(item for item in app.number_input if item.label=="Expense (PKR)").set_value(1500.0)
                next(item for item in app.button if item.label=="Record expense").click().run()
                self.assertFalse(app.exception)
                self.assertTrue(any("Reached" in block.value and "Transport" in block.value for block in app.markdown))
                next(b for b in app.button if b.label=="Sign out").click().run()
                self.assertFalse(app.exception)
                cache_resource.clear()

if __name__=="__main__":unittest.main()
