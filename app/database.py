"""Connections and transactional cursor handling."""
import os
from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def connect():
    return mysql.connector.connect(
        host=os.getenv("SUBTRACK_DB_HOST", "127.0.0.1"),
        port=int(os.getenv("SUBTRACK_DB_PORT", "3306")),
        database=os.getenv("SUBTRACK_DB_NAME", "subtrack"),
        user=os.getenv("SUBTRACK_DB_USER", "subtrack_app"),
        password=os.getenv("SUBTRACK_DB_PASSWORD", ""),
        time_zone="+00:00",
        charset="utf8mb4",
        connection_timeout=5,
    )


@contextmanager
def transaction():
    with connect() as connection:
        connection.start_transaction(isolation_level="READ COMMITTED")
        try:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                yield cursor
            connection.commit()
        except BaseException:
            connection.rollback()
            raise


def read(sql, *params):
    with connect() as connection, connection.cursor(dictionary=True, buffered=True) as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def friendly_error(error):
    return {
        1062: "That record already exists. Check its unique email, name or billing period.",
        1451: "This record is in use and cannot be deleted.",
        1452: "The selected parent record no longer exists. Refresh and choose again.",
        3819: "The entered values violate a database rule. Check dates, amounts and currency.",
        1205: "The record is busy. Please retry the action.",
        1213: "A concurrent change interrupted the action. Please retry.",
    }.get(error.errno, "MySQL could not complete the operation. Check your connection and try again.")
