"""Account, subscription, and payment use cases."""
import re
from calendar import monthrange
from datetime import UTC, date, datetime, time
from decimal import Decimal

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from mysql.connector import Error

from app.database import connect, read, transaction

PASSWORD_HASHER = PasswordHasher()
DUMMY_HASH = PASSWORD_HASHER.hash("fixed timing comparison for unknown account")
STATUSES = ("Active", "Paused", "Cancelled", "Expired")


class ActionError(Exception):
    """A domain error safe to display without exposing database details."""


def password_hash(password):
    if not 12 <= len(password) <= 256:
        raise ActionError("Use a password between 12 and 256 characters.")
    return PASSWORD_HASHER.hash(password)


def name(value, limit):
    value = value.strip()
    if not 1 <= len(value) <= limit:
        raise ActionError(f"Enter a name with 1 to {limit} characters.")
    return value


def register(email, full_name, password):
    email = email.strip().lower()
    if len(email) > 255 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ActionError("Enter a valid email address.")
    full_name = name(full_name, 120)
    hashed = password_hash(password)
    with transaction() as cursor:
        cursor.execute("INSERT INTO Users (email,password_hash) VALUES (%s,%s)", (email, hashed))
        user_id = cursor.lastrowid
        cursor.execute("INSERT INTO UserProfiles VALUES (%s,%s)", (user_id, full_name))
    return user_id


def login(email, password):
    if len(password) > 256 or len(email) > 255:
        return None
    users = read("""SELECT u.user_id,u.password_hash FROM Users u JOIN UserProfiles p USING (user_id)
                   WHERE u.email=%s""", email.strip().lower())
    user = users[0] if users else None
    hashed = user["password_hash"] if user else ""
    if not hashed.startswith("$argon2id$"):
        hashed = DUMMY_HASH
        user = None
    try:
        if PASSWORD_HASHER.verify(hashed, password) and user:
            return user["user_id"]
    except (VerificationError, ValueError):
        pass
    return None


def profile(user_id):
    rows = read("""SELECT user_id,email,full_name,catalogue_role FROM Users
                   JOIN UserProfiles USING (user_id) WHERE user_id=%s""", user_id)
    return rows[0] if rows else None


def update_profile(user_id, full_name):
    with transaction() as cursor:
        cursor.execute("UPDATE UserProfiles SET full_name=%s WHERE user_id=%s",
                       (name(full_name, 120), user_id))


def mask_email(address):
    local, domain = address.split("@", 1)
    return f"{local[:1]}***@{domain[:1]}***"


def terms(amount, currency):
    amount = Decimal(str(amount))
    currency = currency.strip().upper()
    if not amount.is_finite() or not 0 <= amount <= Decimal("99999999.99"):
        raise ActionError("Enter a nonnegative amount up to 99,999,999.99.")
    if amount != amount.quantize(Decimal("0.01")):
        raise ActionError("Enter an amount with at most two decimal places.")
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise ActionError("Enter a three-letter currency code such as TRY, EUR or USD.")
    return amount, currency


def lock_owned(cursor, user_id, subscription_id):
    cursor.execute("""SELECT subscription_id,start_at,next_renewal_at
                      FROM UserSubscriptions WHERE subscription_id=%s AND user_id=%s FOR UPDATE""",
                   (subscription_id, user_id))
    sub = cursor.fetchone()
    if sub is None:
        raise ActionError("That subscription is unavailable for this account.")
    return sub


def current_status(cursor, subscription_id):
    cursor.execute("""SELECT new_status FROM SubscriptionStatusHistory WHERE subscription_id=%s
                      ORDER BY changed_at DESC,history_id DESC LIMIT 1""", (subscription_id,))
    row = cursor.fetchone()
    if row is None:
        raise ActionError("This subscription has incomplete status history.")
    return row["new_status"]


def record_status(cursor, subscription_id, status):
    cursor.execute("""INSERT INTO SubscriptionStatusHistory (subscription_id,new_status,changed_at)
                      SELECT %s,%s,GREATEST(UTC_TIMESTAMP(6),COALESCE(MAX(changed_at),UTC_TIMESTAMP(6)))
                      FROM SubscriptionStatusHistory WHERE subscription_id=%s""",
                   (subscription_id, status, subscription_id))


def sync_reminder(cursor, subscription_id, renewal, active):
    cursor.execute("""UPDATE Notifications SET status='Cancelled'
                      WHERE subscription_id=%s AND status='Pending' AND
                            (renewal_at<>%s OR %s=FALSE)""", (subscription_id, renewal, active))
    if active:
        cursor.execute("""INSERT INTO Notifications (subscription_id,renewal_at)
                          VALUES (%s,%s) ON DUPLICATE KEY UPDATE
                          status=IF(status='Cancelled','Pending',status)""",
                       (subscription_id, renewal))


def add_subscription(user_id, plan_id, start, renewal, amount, currency, allow_duplicate=False):
    amount, currency = terms(amount, currency)
    if renewal <= start:
        raise ActionError("Renewal must be later than the subscription start.")
    with transaction() as cursor:
        # Serialize duplicate checks across all creates by this account.
        cursor.execute("SELECT user_id FROM Users WHERE user_id=%s FOR UPDATE", (user_id,))
        if cursor.fetchone() is None:
            raise ActionError("Sign in again to add a subscription.")
        cursor.execute("SELECT 1 FROM UserSubscriptions WHERE user_id=%s AND plan_id=%s LIMIT 1",
                       (user_id, plan_id))
        if cursor.fetchone() and not allow_duplicate:
            return None
        cursor.execute("""INSERT INTO UserSubscriptions
                          (user_id,plan_id,start_at,next_renewal_at,agreed_price,agreed_currency)
                          VALUES (%s,%s,%s,%s,%s,%s)""",
                       (user_id, plan_id, start, renewal, amount, currency))
        subscription_id = cursor.lastrowid
        record_status(cursor, subscription_id, "Active")
        sync_reminder(cursor, subscription_id, renewal, True)
    return subscription_id


def update_subscription(user_id, subscription_id, renewal, amount, currency, unused, status):
    amount, currency = terms(amount, currency)
    if status not in STATUSES:
        raise ActionError("Choose a supported subscription status.")
    with transaction() as cursor:
        sub = lock_owned(cursor, user_id, subscription_id)
        if renewal <= sub["start_at"]:
            raise ActionError("Renewal must be later than the subscription start.")
        previous = current_status(cursor, subscription_id)
        if previous == "Cancelled" and status != previous:
            raise ActionError("A cancelled subscription stays archived. Add a new one to restart.")
        cursor.execute("""UPDATE UserSubscriptions SET next_renewal_at=%s,agreed_price=%s,
                          agreed_currency=%s,marked_as_unused=%s WHERE subscription_id=%s""",
                       (renewal, amount, currency, unused, subscription_id))
        if previous != status:
            record_status(cursor, subscription_id, status)
        sync_reminder(cursor, subscription_id, renewal, status == "Active")


def refresh_reminders(user_id):
    candidates = read("""SELECT subscription_id FROM v_reminder_schedule
                         WHERE user_id=%s AND status='Pending' AND in_due_window""", user_id)
    for candidate in candidates:
        subscription_id = candidate["subscription_id"]
        with transaction() as cursor:
            sub = lock_owned(cursor, user_id, subscription_id)
            if current_status(cursor, subscription_id) == "Active":
                cursor.execute("""UPDATE Notifications SET status='Sent',sent_at=UTC_TIMESTAMP(6)
                                  WHERE subscription_id=%s AND renewal_at=%s AND status='Pending'
                                  AND UTC_TIMESTAMP(6) >= renewal_at - INTERVAL 24 HOUR
                                  AND UTC_TIMESTAMP(6) < renewal_at""",
                               (subscription_id, sub["next_renewal_at"]))
    return read("""SELECT * FROM v_reminder_schedule
                   WHERE user_id=%s AND status='Sent' AND in_due_window ORDER BY renewal_at""", user_id)


def billing_period_bounds(start, cycle, period_date):
    """Return inclusive start and exclusive end, anchored to the original date."""
    span = {"Monthly": 1, "Yearly": 12}[cycle]

    def anniversary(months):
        year_offset, month_index = divmod(start.month - 1 + months, 12)
        year, month = start.year + year_offset, month_index + 1
        return date(year, month, min(start.day, monthrange(year, month)[1]))

    elapsed_months = (period_date.year - start.year) * 12 + period_date.month - start.month
    months = (elapsed_months // span) * span
    if anniversary(months) > period_date:
        months -= span
    return anniversary(months), anniversary(months + span)


def confirm_payment(user_id, subscription_id, period_date, amount, currency, paid_on):
    amount, currency = terms(amount, currency)
    try:
        with transaction() as cursor:
            sub = lock_owned(cursor, user_id, subscription_id)
            start = sub["start_at"].date()
            today = datetime.now(UTC).date()
            if not start <= period_date <= today:
                return "invalid_period", None
            if not start <= paid_on <= today:
                return "invalid_paid_date", None
            cursor.execute("""SELECT p.billing_cycle FROM UserSubscriptions us
                              JOIN SubscriptionPlans p USING (plan_id) WHERE us.subscription_id=%s""",
                           (subscription_id,))
            period, end = billing_period_bounds(start, cursor.fetchone()["billing_cycle"], period_date)
            cursor.execute("""SELECT payment_id,payment_status FROM Payments
                              WHERE subscription_id=%s AND billing_period_start >= %s
                                AND billing_period_start < %s
                              ORDER BY (billing_period_start=%s) DESC,billing_period_start FOR UPDATE""",
                           (subscription_id, period, end, period))
            payments = cursor.fetchall()
            if any(row["payment_status"] == "Paid" for row in payments):
                return "duplicate", None
            payment = payments[0] if payments else None
            if payment and payment["payment_status"] != "Pending":
                return "failed_period", None
            paid_at = datetime.combine(paid_on, time.min)
            if payment:
                payment_id = payment["payment_id"]
                cursor.execute("""UPDATE Payments SET amount=%s,currency=%s,payment_status='Paid',
                                  billing_period_start=%s,paid_at=%s WHERE payment_id=%s""",
                               (amount, currency, period, paid_at, payment_id))
            else:
                cursor.execute("""INSERT INTO Payments
                                  (subscription_id,billing_period_start,amount,currency,payment_status,paid_at)
                                  VALUES (%s,%s,%s,%s,'Paid',%s)""",
                               (subscription_id, period, amount, currency, paid_at))
                payment_id = cursor.lastrowid
            cursor.execute("SELECT next_number FROM ReceiptSequence WHERE sequence_id=1 FOR UPDATE")
            receipt_number = cursor.fetchone()["next_number"]
            cursor.execute("INSERT INTO PaymentReceipts (receipt_number,payment_id) VALUES (%s,%s)",
                           (receipt_number, payment_id))
            cursor.execute("UPDATE ReceiptSequence SET next_number=next_number+1 WHERE sequence_id=1")
        return "confirmed", receipt_number
    except ActionError:
        return "unauthorized", None
    except Error as error:
        if error.errno == 1062 and "uq_payment_period" in error.msg:
            return "duplicate", None
        return "failure", None


def payment_history(user_id, subscription_id):
    return read("""SELECT p.payment_id,p.billing_period_start,p.amount,p.currency,p.payment_status,
                          p.paid_at,r.receipt_number,r.issued_at,r.voided_at
                   FROM Payments p JOIN UserSubscriptions us USING (subscription_id)
                   LEFT JOIN PaymentReceipts r USING (payment_id)
                   WHERE us.user_id=%s AND us.subscription_id=%s
                   ORDER BY p.billing_period_start DESC""", user_id, subscription_id)


def catalog():
    return read("""SELECT p.*,s.service_name,c.category_name FROM SubscriptionPlans p
                   JOIN Services s USING (service_id) JOIN Categories c USING (category_id)
                   ORDER BY s.service_name,p.plan_name,p.billing_cycle""")


def require_catalogue_access(cursor, user_id, administrator=False):
    cursor.execute("SELECT catalogue_role FROM Users WHERE user_id=%s FOR SHARE", (user_id,))
    row = cursor.fetchone()
    if row is None or (administrator and row["catalogue_role"] != "Admin"):
        raise ActionError("Your account cannot perform this catalogue action.")


def add_catalogue_entry(user_id, service_id, category_id, service_name, plan, price, currency, cycle):
    price, currency = terms(price, currency)
    with transaction() as cursor:
        require_catalogue_access(cursor, user_id)
        if service_id is None:
            cursor.execute("INSERT INTO Services (category_id,service_name) VALUES (%s,%s)",
                           (category_id, name(service_name, 120)))
            service_id = cursor.lastrowid
        cursor.execute("""INSERT INTO SubscriptionPlans
                          (service_id,plan_name,standard_price,currency,billing_cycle)
                          VALUES (%s,%s,%s,%s,%s)""", (service_id, name(plan, 100), price, currency, cycle))


def maintain_catalogue(user_id, action, record_id=None, label="", price=None):
    with transaction() as cursor:
        require_catalogue_access(cursor, user_id, administrator=True)
        if action == "add_category":
            cursor.execute("INSERT INTO Categories (category_name) VALUES (%s)", (name(label, 60),))
        elif action == "rename_category":
            cursor.execute("UPDATE Categories SET category_name=%s WHERE category_id=%s",
                           (name(label, 60), record_id))
        elif action == "rename_service":
            cursor.execute("UPDATE Services SET service_name=%s WHERE service_id=%s",
                           (name(label, 120), record_id))
        elif action == "update_plan":
            checked_price, _ = terms(price, "USD")
            cursor.execute("UPDATE SubscriptionPlans SET plan_name=%s,standard_price=%s WHERE plan_id=%s",
                           (name(label, 100), checked_price, record_id))
        elif action == "delete_plan":
            cursor.execute("DELETE FROM SubscriptionPlans WHERE plan_id=%s", (record_id,))
        elif action == "delete_service":
            cursor.execute("DELETE FROM Services WHERE service_id=%s", (record_id,))
        elif action == "delete_category":
            cursor.execute("DELETE FROM Categories WHERE category_id=%s", (record_id,))
        else:
            raise ActionError("Unsupported catalogue action.")
