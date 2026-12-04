"""Exercise actual Streamlit widgets against an existing disposable test schema."""
import argparse
import configparser
from datetime import UTC, date, datetime
from decimal import Decimal
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--admin-config", required=True)
parser.add_argument("--schema", required=True)
args = parser.parse_args()
if not re.fullmatch(r"subtrack_test_[0-9a-f]{10}", args.schema):
    parser.error("Use the disposable schema printed by mysql_integration.py.")
config = configparser.ConfigParser(interpolation=None)
config.read(args.admin_config)
os.environ.update({f"SUBTRACK_DB_{key.upper()}": value for key, value in config["client"].items()
                   if key in ("host", "port", "user", "password")})
os.environ["SUBTRACK_DB_NAME"] = args.schema

from app.database import read, transaction

tag = uuid4().hex
email = f"{tag}@example.test"
password = f"test-{tag}"


def widget(items, label):
    return next(item for item in items if item.label == label)


def run(at):
    at.run()
    assert not at.exception, [item.message for item in at.exception]
    return at


def click(at, label):
    widget(at.button, label).click()
    return run(at)


def page(at, name):
    widget(at.radio, "Navigate").set_value(name)
    return run(at)


def login(at, address, secret):
    widget(at.text_input, "Email").set_value(address)
    widget(at.text_input, "Password").set_value(secret)
    return click(at, "Sign in")


at = run(AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=15))
widget(at.text_input, "Display name").set_value("UI Test Account")
[item for item in at.text_input if item.label == "Email"][-1].set_value(email)
widget(at.text_input, "Password (at least 12 characters)").set_value(password)
click(at, "Create account")
assert any(item.value == "Overview" for item in at.title)
assert not at.error
user_id = at.session_state.user_id
click(at, "Sign out")
login(at, email, "incorrect password")
assert any("incorrect" in item.value for item in at.error)
login(at, email, password)
assert at.session_state.user_id == user_id
print("PASS registration, sign out, failed authentication and valid login")

page(at, "Add subscription")
widget(at.date_input, "Start date (UTC)").set_value(date(2024, 1, 31))
click(at, "Add subscription")
assert not at.error, [item.value for item in at.error]
subscriptions = read("SELECT * FROM v_subscription_details WHERE user_id=%s", user_id)
assert len(subscriptions) == 1
sid = subscriptions[0]["subscription_id"]
page(at, "Add subscription")
click(at, "Add subscription")
assert any("already track" in item.value for item in at.warning)
click(at, "Add this duplicate")
assert len(read("SELECT subscription_id FROM UserSubscriptions WHERE user_id=%s", user_id)) == 2
print("PASS create subscription and explicit duplicate confirmation")

page(at, "Subscriptions")
widget(at.selectbox, "Subscription").set_value(sid)
run(at)
widget(at.checkbox, "Mark as unused").set_value(True)
click(at, "Save changes")
assert read("SELECT subscription_id FROM v_active_unused_subscriptions WHERE subscription_id=%s", sid)
widget(at.checkbox, "I confirm this payment actually occurred.").set_value(True)
widget(at.number_input, "Amount actually paid").set_value(6.25)
widget(at.text_input, "Payment currency").set_value("EUR")
widget(at.date_input, "Date within billing period (UTC)").set_value(date(2024, 3, 15))
widget(at.date_input, "Actual payment date (UTC)").set_value(date(2024, 3, 2))
click(at, "Confirm payment")
payment, = read("SELECT * FROM Payments WHERE subscription_id=%s", sid)
assert payment["amount"] == Decimal("6.25") and payment["paid_at"] == datetime(2024, 3, 2)
assert payment["billing_period_start"] == date(2024, 2, 29)

widget(at.checkbox, "I confirm this payment actually occurred.").set_value(True)
widget(at.date_input, "Date within billing period (UTC)").set_value(date(2024, 3, 20))
click(at, "Confirm payment")
assert any("already confirmed for this billing period" in item.value for item in at.error)
assert read("SELECT COUNT(*) AS n FROM Payments WHERE subscription_id=%s", sid)[0]["n"] == 1

widget(at.checkbox, "I confirm this payment actually occurred.").set_value(True)
widget(at.date_input, "Date within billing period (UTC)").set_value(date(2024, 3, 31))
widget(at.date_input, "Actual payment date (UTC)").set_value(datetime.now(UTC).date())
widget(at.number_input, "Amount actually paid").set_value(6.25)
widget(at.text_input, "Payment currency").set_value("EUR")
click(at, "Confirm payment")
assert not at.error, [item.value for item in at.error]
widget(at.selectbox, "Status").set_value("Cancelled")
click(at, "Save changes")
assert read("SELECT current_status FROM v_current_subscription_status WHERE subscription_id=%s", sid)[0]["current_status"] == "Cancelled"
assert read("SELECT paid_at FROM Payments WHERE subscription_id=%s", sid)[0]["paid_at"]
page(at, "Overview")
assert not at.error
assert widget(at.metric, "Confirmed this month").value == "6.25 EUR"
print("PASS edit, unused flag, actual payment date, canonical duplicate alert, archive, and live dashboard KPI")

with transaction() as cursor:
    cursor.execute("UPDATE Users SET catalogue_role='Admin' WHERE user_id=%s", (user_id,))
page(at, "Catalogue")
widget(at.selectbox, "Action").set_value("delete_plan")
run(at)
widget(at.selectbox, "Plan").set_value(subscriptions[0]["plan_id"])
widget(at.checkbox, "Delete this entry if it has no dependent records.").set_value(True)
click(at, "Apply catalogue change")
assert any("in use" in item.value for item in at.error)
widget(at.selectbox, "Action").set_value("add_category")
run(at)
label = f"UI category {tag[:8]}"
widget(at.text_input, "Name").set_value(label)
click(at, "Apply catalogue change")
category = read("SELECT category_id FROM Categories WHERE category_name=%s", label)[0]["category_id"]
widget(at.selectbox, "Action").set_value("delete_category")
run(at)
widget(at.selectbox, "Category to maintain").set_value(category)
widget(at.checkbox, "Delete this entry if it has no dependent records.").set_value(True)
click(at, "Apply catalogue change")
assert not read("SELECT category_id FROM Categories WHERE category_id=%s", category)
print("PASS real FK deletion alert, admin create and eligible hard delete")

# Instantiate the app again with a separate Streamlit session.
new_session = run(AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=15))
login(new_session, email, password)
assert widget(new_session.metric, "Confirmed this month").value == "6.25 EUR"
assert read("SELECT COUNT(*) AS n FROM UserSubscriptions WHERE user_id=%s", user_id)[0]["n"] == 2
print("PASS application reinitialization, separate login and persisted data")
