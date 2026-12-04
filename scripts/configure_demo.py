"""Assign a local password to a disabled synthetic account or promote an existing user."""
import argparse
from getpass import getpass
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database import transaction
from app.service import password_hash

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("email")
parser.add_argument("--activate-seed", action="store_true")
parser.add_argument("--admin", action="store_true")
args = parser.parse_args()
if not (args.activate_seed or args.admin):
    parser.error("Choose --activate-seed, --admin, or both.")
email = args.email.strip().lower()
hashed = None
if args.activate_seed:
    if not email.endswith("@example.test"):
        parser.error("Only fictional @example.test accounts may be activated by this script.")
    entered = getpass("New local login password: ")
    if entered != getpass("Repeat password: "):
        parser.error("Passwords differ.")
    hashed = password_hash(entered)
with transaction() as cursor:
    cursor.execute("SELECT password_hash FROM Users WHERE email=%s FOR UPDATE", (email,))
    account = cursor.fetchone()
    if account is None:
        parser.error("Account does not exist.")
    if hashed:
        if account["password_hash"] != "disabled":
            parser.error("The synthetic account already has a password.")
        cursor.execute("UPDATE Users SET password_hash=%s WHERE email=%s", (hashed, email))
    if args.admin:
        cursor.execute("UPDATE Users SET catalogue_role='Admin' WHERE email=%s", (email,))
print("Account configured.")
