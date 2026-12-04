"""Streamlit entry point. Run from the repository root with python -m streamlit."""
from datetime import UTC, datetime, timedelta
from pathlib import Path
import sys

import pandas as pd
import streamlit as st
from mysql.connector import Error

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database import friendly_error, read
from app import service

st.set_page_config(page_title="SubTrack", page_icon="◷", layout="wide")


def table(rows):
    if rows:
        columns = {key: key.replace("_", " ").capitalize() for key in rows[0]}
        st.dataframe(rows, hide_index=True, width="stretch", column_config=columns)
    else:
        st.info("No records to show.")


def notice(message):
    st.session_state.notice = message
    st.rerun()


def authentication():
    st.title("SubTrack")
    st.write("Track renewals and confirmed subscription spending.")
    sign_in, sign_up = st.tabs(["Sign in", "Register"])
    with sign_in, st.form("login", clear_on_submit=True):
        email = st.text_input("Email", max_chars=255)
        password = st.text_input("Password", type="password", max_chars=256)
        if st.form_submit_button("Sign in", type="primary"):
            user_id = service.login(email, password)
            if user_id is None:
                st.error("Email or password is incorrect.")
            else:
                st.session_state.user_id = user_id
                st.rerun()
    with sign_up, st.form("register", clear_on_submit=True):
        full_name = st.text_input("Display name", max_chars=120)
        email = st.text_input("Email", max_chars=255)
        password = st.text_input("Password (at least 12 characters)", type="password", max_chars=256)
        if st.form_submit_button("Create account"):
            st.session_state.user_id = service.register(email, full_name, password)
            notice("Account created.")


def dashboard(user_id):
    st.title("Overview")
    now = datetime.now(UTC)
    counts = read("""SELECT COUNT(*) AS active_count FROM v_subscription_details
                     WHERE user_id=%s AND current_status='Active'""", user_id)[0]
    upcoming = read("""SELECT service_name,plan_name,next_renewal_at,projected_amount,currency
                       FROM v_upcoming_renewals WHERE user_id=%s
                       AND next_renewal_at < UTC_TIMESTAMP(6) + INTERVAL 30 DAY
                       ORDER BY next_renewal_at,subscription_id""", user_id)
    unused = read("""SELECT service_name,plan_name,agreed_price,agreed_currency
                     FROM v_active_unused_subscriptions WHERE user_id=%s
                     ORDER BY service_name,subscription_id""", user_id)
    month = read("""SELECT currency,confirmed_total FROM v_monthly_confirmed_spending
                    WHERE user_id=%s AND spending_month=%s ORDER BY currency""",
                 user_id, now.year * 100 + now.month)
    left, middle, right = st.columns(3)
    left.metric("Active subscriptions", counts["active_count"])
    middle.metric("Nearest renewal within 30 days (UTC)",
                  upcoming[0]["next_renewal_at"].strftime("%d %b · %H:%M") if upcoming else "—")
    right.metric("Confirmed this month", " · ".join(
        f"{row['confirmed_total']:,.2f} {row['currency']}" for row in month
    ) or "—")

    st.subheader("Renewal reminders")
    st.caption("Refresh this page during the 24 hours before renewal to see due in-app reminders. Times are UTC.")
    st.button("Refresh reminders")
    reminders = service.refresh_reminders(user_id)
    if not reminders:
        st.info("No reminders due right now.")
    for reminder in reminders:
        message = (
            f"{reminder['service_name']} · {reminder['plan_name']} "
            f"renews {reminder['renewal_at']:%d %b %Y at %H:%M} UTC."
        )
        if reminder["marked_as_unused"]:
            message += " You marked this subscription unused. Review whether to keep paying."
        st.warning(message)

    st.subheader("Next 30 days · projected")
    table(upcoming)
    st.subheader("Active and marked unused")
    table(unused)

    st.subheader("Confirmed spending")
    monthly = read("""SELECT spending_month,currency,confirmed_total FROM v_monthly_confirmed_spending
                      WHERE user_id=%s ORDER BY spending_month,currency""", user_id)
    if monthly:
        monthly_data = pd.DataFrame(monthly)
        counts_by_currency = monthly_data["currency"].value_counts()
        currencies = sorted(counts_by_currency.index)
        currency = st.selectbox("Chart currency", currencies,
                                index=currencies.index(counts_by_currency.idxmax()))
        data = monthly_data.loc[monthly_data["currency"] == currency].copy()
        data["month"] = pd.to_datetime(data["spending_month"].astype(str), format="%Y%m").dt.strftime("%Y-%m")
        data["confirmed_total"] = data["confirmed_total"].astype(float)
        st.bar_chart(data, x="month", y="confirmed_total", x_label="Month (UTC)",
                     y_label=f"Confirmed spending ({currency})")
    annual = read("""SELECT FLOOR(spending_month/100) AS spending_year,currency,
                            SUM(confirmed_total) AS confirmed_total
                     FROM v_monthly_confirmed_spending WHERE user_id=%s
                     GROUP BY spending_year,currency ORDER BY spending_year DESC,currency""", user_id)
    a, b, c = st.tabs(["Monthly", "Annual", "By category"])
    with a:
        table(monthly)
    with b:
        table(annual)
    with c:
        table(read("""SELECT spending_year,category_name,currency,confirmed_total
                      FROM v_category_confirmed_spending WHERE user_id=%s
                      ORDER BY spending_year DESC,category_name,currency""", user_id))


def date_and_time(label, default, key):
    day, clock = st.columns(2)
    return datetime.combine(
        day.date_input(f"{label} date (UTC)", default.date(), key=f"{key}_date"),
        clock.time_input(f"{label} time (UTC)", default.time(), step=60, key=f"{key}_time"),
    )


def add_subscription(user_id):
    st.title("Add subscription")
    plans = {row["plan_id"]: row for row in service.catalog()}
    if not plans:
        st.info("Add a plan in the Catalogue first.")
        return
    plan_id = st.selectbox("Plan", list(plans), format_func=lambda key: (
        f"{plans[key]['service_name']} · {plans[key]['plan_name']} · {plans[key]['billing_cycle']}"))
    plan = plans[plan_id]
    now = datetime.now(UTC).replace(tzinfo=None, second=0, microsecond=0)
    interval = pd.DateOffset(months=1) if plan["billing_cycle"] == "Monthly" else pd.DateOffset(years=1)
    with st.form(f"subscription-{plan_id}"):
        start = date_and_time("Start", now, f"start-{plan_id}")
        renewal = date_and_time("Next renewal", (now + interval).to_pydatetime(), f"renewal-{plan_id}")
        price = st.number_input("Agreed price", min_value=0.0, max_value=99999999.99,
                                value=float(plan["standard_price"]), step=0.01, format="%.2f")
        currency = st.text_input("Agreed currency", plan["currency"], max_chars=3)
        if st.form_submit_button("Add subscription", type="primary"):
            st.session_state.pop("pending_duplicate", None)
            args = (user_id, plan_id, start, renewal, price, currency)
            if service.add_subscription(*args) is None:
                st.session_state.pending_duplicate = args
            else:
                notice("Subscription added.")
    duplicate = st.session_state.get("pending_duplicate")
    if duplicate and duplicate[:2] == (user_id, plan_id):
        st.warning(
            f"You already track this plan. The duplicate would renew {duplicate[3]:%Y-%m-%d %H:%M} "
            f"UTC at {duplicate[4]:,.2f} {duplicate[5].upper()}."
        )
        confirm, back = st.columns(2)
        if confirm.button("Add this duplicate"):
            service.add_subscription(*duplicate, allow_duplicate=True)
            del st.session_state.pending_duplicate
            notice("Duplicate subscription added.")
        if back.button("Dismiss duplicate request"):
            del st.session_state.pending_duplicate
            st.rerun()


def subscriptions(user_id):
    st.title("Subscriptions")
    rows = read("""SELECT * FROM v_subscription_details WHERE user_id=%s
                   ORDER BY next_renewal_at,subscription_id""", user_id)
    table([{key: row[key] for key in ("subscription_id","service_name","plan_name","current_status",
                                     "next_renewal_at","agreed_price","agreed_currency","marked_as_unused")}
           for row in rows])
    if not rows:
        return
    by_id = {row["subscription_id"]: row for row in rows}
    sid = st.selectbox("Subscription", by_id, format_func=lambda key: (
        f"{by_id[key]['service_name']} · {by_id[key]['plan_name']} · #{key}"))
    sub = by_id[sid]
    status = sub["current_status"]
    detail_tab, payment_tab, history_tab = st.tabs(["Manage", "Payments", "Status history"])
    with detail_tab:
        if status == "Cancelled":
            st.info("This subscription is archived. Its history remains available.")
        else:
            with st.form(f"edit-{sid}"):
                renewal = date_and_time("Next renewal", sub["next_renewal_at"], f"edit-{sid}-renew")
                price = st.number_input("Agreed price", min_value=0.0, max_value=99999999.99,
                                        value=float(sub["agreed_price"]), step=0.01, format="%.2f")
                currency = st.text_input("Agreed currency", sub["agreed_currency"], max_chars=3)
                unused = st.checkbox("Mark as unused", value=bool(sub["marked_as_unused"]))
                updated_status = st.selectbox("Status", service.STATUSES, index=service.STATUSES.index(status))
                if st.form_submit_button("Save changes", type="primary"):
                    service.update_subscription(user_id, sid, renewal, price, currency, unused, updated_status)
                    notice("Subscription archived in SubTrack." if updated_status == "Cancelled" else "Subscription saved.")
            st.caption("Cancelling here archives the local record. Manage your provider subscription separately.")
    with payment_tab:
        payments = service.payment_history(user_id, sid)
        table(payments)
        pending = {record["billing_period_start"]: record for record in payments
                   if record["payment_status"] == "Pending"}
        selected = st.selectbox("Payment to confirm", [None, *pending],
                                format_func=lambda value: str(value) if value else "Another billing period",
                                key=f"pending-{sid}")
        defaults = pending[selected] if selected else {"amount": sub["agreed_price"], "currency": sub["agreed_currency"]}
        today = datetime.now(UTC).date()
        with st.form(f"payment-{sid}-{selected}"):
            period = selected or st.date_input("Date within billing period (UTC)", today)
            st.caption("The subscription's original start date determines the billing period.")
            paid_on = st.date_input("Actual payment date (UTC)", today)
            amount = st.number_input("Amount actually paid", min_value=0.0, max_value=99999999.99,
                                     value=float(defaults["amount"]), step=0.01, format="%.2f")
            currency = st.text_input("Payment currency", defaults["currency"], max_chars=3)
            paid = st.checkbox("I confirm this payment actually occurred.")
            if st.form_submit_button("Confirm payment", type="primary"):
                if not paid:
                    st.error("Confirm that the payment occurred before saving.")
                else:
                    outcome, receipt = service.confirm_payment(user_id, sid, period, amount, currency, paid_on)
                    if outcome == "confirmed":
                        notice(f"Payment confirmed. Internal receipt #{receipt}.")
                    st.error({
                        "duplicate": "A payment was already confirmed for this billing period.",
                        "unauthorized": "This subscription is unavailable for your account.",
                        "invalid_period": "Choose a billing period from the subscription start through today.",
                        "invalid_paid_date": "Enter an actual payment date from the subscription start through today.",
                        "failed_period": "This period has a failed payment. Its record was retained.",
                        "failure": "The payment could not be saved. No partial confirmation was recorded.",
                    }[outcome])
    with history_tab:
        table(read("""SELECT h.new_status,h.changed_at FROM SubscriptionStatusHistory h
                      JOIN UserSubscriptions us USING (subscription_id)
                      WHERE us.user_id=%s AND us.subscription_id=%s
                      ORDER BY h.changed_at DESC,h.history_id DESC""", user_id, sid))


def catalogue(user_id, administrator):
    st.title("Catalogue")
    plans = service.catalog()
    table(plans)
    categories = {row["category_id"]: row["category_name"] for row in
                  read("SELECT category_id,category_name FROM Categories ORDER BY category_name")}
    services = {row["service_id"]: row["service_name"] for row in
                read("SELECT service_id,service_name FROM Services ORDER BY service_name")}
    with st.expander("Add a missing service or plan"):
        service_id = st.selectbox("Provider", [None, *services],
                                  format_func=lambda key: services.get(key, "New provider"))
        with st.form("catalogue-create"):
            category_id = None
            provider = ""
            if service_id is None:
                category_id = st.selectbox("Category", categories, format_func=categories.get)
                provider = st.text_input("Provider name", max_chars=120)
            plan = st.text_input("Plan name", max_chars=100)
            cycle = st.selectbox("Billing cycle", ["Monthly", "Yearly"])
            price = st.number_input("Standard price", min_value=0.0, max_value=99999999.99, step=0.01)
            currency = st.text_input("Currency", "TRY", max_chars=3)
            if st.form_submit_button("Save catalogue entry"):
                if service_id is None and category_id is None:
                    raise service.ActionError("A catalogue administrator must add a category first.")
                service.add_catalogue_entry(user_id, service_id, category_id, provider, plan, price, currency, cycle)
                notice("Catalogue entry added.")
    if administrator:
        actions = {
            "add_category": "Add category", "rename_category": "Rename category",
            "rename_service": "Rename service", "update_plan": "Update plan name / price",
            "delete_plan": "Delete plan", "delete_service": "Delete service", "delete_category": "Delete category",
        }
        with st.expander("Catalogue maintenance"):
            action = st.selectbox("Action", actions, format_func=actions.get)
            with st.form(f"catalogue-{action}"):
                target = None
                price = None
                label = ""
                if action.endswith("category") and action != "add_category":
                    target = st.selectbox("Category to maintain", categories, format_func=categories.get)
                elif action.endswith("service"):
                    target = st.selectbox("Service", services, format_func=services.get)
                elif action.endswith("plan"):
                    labels = {p["plan_id"]: f"{p['service_name']} · {p['plan_name']} · {p['billing_cycle']}" for p in plans}
                    target = st.selectbox("Plan", labels, format_func=labels.get)
                if action.startswith("delete"):
                    authorize = st.checkbox("Delete this entry if it has no dependent records.")
                else:
                    authorize = True
                    label = st.text_input("Name")
                if action == "update_plan":
                    price = st.number_input("New standard price", min_value=0.0, max_value=99999999.99, step=0.01)
                if st.form_submit_button("Apply catalogue change"):
                    if not authorize or (target is None and action != "add_category"):
                        raise service.ActionError("Select an entry and confirm the action.")
                    service.maintain_catalogue(user_id, action, target, label, price)
                    notice("Catalogue change saved.")


def main():
    user_id = st.session_state.get("user_id")
    if user_id is None:
        authentication()
        return
    account = service.profile(user_id)
    if account is None:
        st.session_state.clear()
        st.rerun()
    with st.sidebar:
        st.title("SubTrack")
        st.write(account["full_name"])
        page = st.radio("Navigate", ["Overview", "Subscriptions", "Add subscription", "Catalogue", "Profile"])
        if st.button("Sign out"):
            st.session_state.clear()
            st.rerun()
    message = st.session_state.pop("notice", None)
    if message:
        st.success(message)
    if page == "Overview":
        dashboard(user_id)
    elif page == "Subscriptions":
        subscriptions(user_id)
    elif page == "Add subscription":
        add_subscription(user_id)
    elif page == "Catalogue":
        catalogue(user_id, account["catalogue_role"] == "Admin")
    else:
        st.title("Profile")
        st.write(service.mask_email(account["email"]))
        with st.form("profile"):
            full_name = st.text_input("Display name", account["full_name"], max_chars=120)
            if st.form_submit_button("Save profile"):
                service.update_profile(user_id, full_name)
                notice("Profile saved.")


try:
    main()
except Error as error:
    st.error(friendly_error(error))
except service.ActionError as error:
    st.error(str(error))
