import sqlite3
import pytest
import os

# To make this test run, we need to import from the parent directory.
# This is a common pattern in Python testing.
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Set dummy environment variables before importing the main script
# to prevent TokenValidationError and other initialization errors.
os.environ['TELEGRAM_TOKEN'] = '123456:ABC-DEF'
os.environ['OPENAI_API_KEY'] = 'dummy'
os.environ['API_ID'] = '123456'
os.environ['API_HASH'] = 'dummy'
os.environ['GOOGLE_API_KEY'] = 'dummy'
os.environ['GOOGLE_CSE_ID'] = 'dummy'

# We need to set up a test database. We can't use the real one.
# Let's modify the DB_PATH from run_jules before importing it.
# A better way would be to refactor run_jules.py to not have global side effects,
# but for now, this is a pragmatic approach.
import run_jules
run_jules.DB_PATH = 'data/test_bot_data.db'
run_jules.conn = sqlite3.connect(run_jules.DB_PATH, check_same_thread=False)
run_jules.cursor = run_jules.conn.cursor()

from run_jules import setup_database, DB_PATH

@pytest.fixture(scope="module")
def db_connection():
    # Define test DB path and ensure directory exists
    test_db_path = 'data/test_bot_data.db'
    os.makedirs(os.path.dirname(test_db_path), exist_ok=True)

    # Clean up any previous test database
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

    # Create a dedicated connection and cursor for the test
    test_conn = sqlite3.connect(test_db_path)
    test_cursor = test_conn.cursor()

    # Monkeypatch the global cursor in run_jules JUST for the setup
    original_cursor = run_jules.cursor
    run_jules.cursor = test_cursor

    # Run the setup function using the monkeypatched cursor
    setup_database()

    # Restore the original cursor
    run_jules.cursor = original_cursor

    # Yield the connection for the test function to use for assertions
    yield test_conn

    # Clean up after the test module has finished
    test_conn.close()
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

def test_all_tables_are_created(db_connection):
    """
    Tests if the setup_database function correctly creates all expected tables.
    """
    cursor = db_connection.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]

    expected_tables = [
        'channels',
        'channel_photos',
        'scheduled_posts',
        'published_posts',
        'analytics_data',
        'campaigns',
        'campaign_posts',
        'campaign_confirmation_requests'
    ]

    # Check that all expected tables exist
    for table_name in expected_tables:
        assert table_name in tables, f"Table '{table_name}' was not created."

        # We don't check for unexpected tables, as SQLite may create its own internal tables (e.g., sqlite_sequence).
