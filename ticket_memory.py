import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_NAME = str(Path(__file__).resolve().parent / 'tickets.db')


class TicketMemory:
    def __init__(self):
        self.create_database()

    def connect(self):
        return sqlite3.connect(DB_NAME, timeout=10)

    def create_database(self):
        with self.connect() as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL, body TEXT NOT NULL,
                ticket_type TEXT, priority TEXT, department TEXT,
                action TEXT, status TEXT, created_at TEXT, updated_at TEXT
            )''')
            conn.execute('''CREATE TABLE IF NOT EXISTS ticket_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL UNIQUE,
                review_status TEXT NOT NULL DEFAULT 'Pending Human Review',
                original_predictions TEXT NOT NULL,
                original_response TEXT NOT NULL,
                reviewed_ticket_type TEXT,
                reviewed_priority TEXT,
                reviewed_department TEXT,
                reviewed_action TEXT,
                reviewed_response TEXT,
                reviewer TEXT,
                review_note TEXT,
                reviewed_at TEXT,
                FOREIGN KEY(ticket_id) REFERENCES tickets(id)
            )''')

    def save_ticket(self, subject, body, result):
        now = datetime.now().isoformat(timespec='seconds')
        with self.connect() as conn:
            cursor = conn.execute('''INSERT INTO tickets
                (subject,body,ticket_type,priority,department,action,status,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?)''',
                (subject, body, result['ticket_type'], result['priority'],
                 result['department'], result['action'], result['status'], now, now))
            return cursor.lastrowid

    def create_review(self, ticket_id, predictions, response):
        with self.connect() as conn:
            conn.execute('''INSERT OR IGNORE INTO ticket_reviews
                (ticket_id, original_predictions, original_response)
                VALUES (?,?,?)''',
                (ticket_id, json.dumps(predictions, default=str), response))
            conn.execute('''UPDATE tickets SET status=?, updated_at=? WHERE id=?''',
                ('Pending Human Review', datetime.now().isoformat(timespec='seconds'), ticket_id))

    def get_review(self, ticket_id):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute('SELECT * FROM ticket_reviews WHERE ticket_id=?', (ticket_id,)).fetchone()
            return dict(row) if row else None

    def submit_review(self, ticket_id, outcome, reviewer, corrections, note=''):
        if outcome not in ('Approved', 'Rejected', 'Declined'):
            raise ValueError('Review outcome must be Approved, Rejected or Declined.')
        if not reviewer.strip():
            raise ValueError('Reviewer name is required.')
        if not self.get_review(ticket_id):
            raise ValueError('Review record does not exist.')
        now = datetime.now().isoformat(timespec='seconds')
        with self.connect() as conn:
            cursor = conn.execute('''UPDATE ticket_reviews SET
                review_status=?, reviewed_ticket_type=?, reviewed_priority=?,
                reviewed_department=?, reviewed_action=?, reviewed_response=?,
                reviewer=?, review_note=?, reviewed_at=?
                WHERE ticket_id=? AND review_status='Pending Human Review' ''',
                (outcome, corrections['ticket_type'], corrections['priority'],
                 corrections['department'], corrections['action'], corrections['response'],
                 reviewer.strip(), note.strip(), now, ticket_id))
            if cursor.rowcount != 1:
                raise ValueError('Ticket has already been reviewed. Refresh the page.')
            conn.execute('''UPDATE tickets SET ticket_type=?, priority=?, department=?,
                action=?, status=?, updated_at=? WHERE id=?''',
                (corrections['ticket_type'], corrections['priority'], corrections['department'],
                 corrections['action'], outcome, now, ticket_id))
        return True

    def get_ticket(self, ticket_id):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute('SELECT * FROM tickets WHERE id=?', (ticket_id,)).fetchone()
            return dict(row) if row else None

    def update_status(self, ticket_id, new_status):
        now = datetime.now().isoformat(timespec='seconds')
        with self.connect() as conn:
            cursor = conn.execute('UPDATE tickets SET status=?, updated_at=? WHERE id=?',
                                  (new_status, now, ticket_id))
            return cursor.rowcount > 0

    def get_all_tickets(self):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute('SELECT * FROM tickets ORDER BY id DESC').fetchall()
            return [dict(row) for row in rows]

    def get_all_reviews(self):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute('''SELECT r.ticket_id, t.subject, r.review_status,
                r.reviewer, r.review_note, r.reviewed_at FROM ticket_reviews r
                JOIN tickets t ON t.id=r.ticket_id ORDER BY r.ticket_id DESC''').fetchall()
            return [dict(row) for row in rows]
