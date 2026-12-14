"""Transaction durability and semantic equivalence, not proof-gate evidence."""
import json
import contextlib
import io
import sqlite3
import unittest
from unittest.mock import patch

from .stream import load_batch


def database():
    db = sqlite3.connect(':memory:')
    db.executescript('''
        CREATE TABLE modules(name TEXT PRIMARY KEY, indexed INTEGER, imports TEXT);
        CREATE TABLE declarations(id TEXT, owner TEXT, edges TEXT, kind TEXT, type_hash TEXT,
                                  PRIMARY KEY(id,owner));
        INSERT INTO modules VALUES ('A',0,NULL),('B',0,NULL),('prior',1,'[]');
    ''')
    return db


def rows():
    return [dict(module='A', count=1, imports=['prior']),
            dict(key=['a'], edges=[['prior']], kind='theorem', typeHash=1),
            dict(complete='A'), dict(module='B', count=1, imports=['A']),
            dict(key=['b'], edges=[['a']], kind='other', typeHash=2),
            dict(complete='B')]


class BatchCommitTests(unittest.TestCase):
    def test_flag_cannot_enable_unvalidated_trim_or_full_report(self):
        from .v01 import main
        for command in ['trim', 'report']:
            with self.subTest(command=command), patch('stage1.v01.Pipeline') as pipeline:
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    main([command, '/unused-input', '--target', 'kept', '--out', '/unused-output',
                          '--analysis-batch-commit'])
                pipeline.assert_not_called()

    def test_exact_rows_and_one_durable_commit_per_verified_batch(self):
        old, new = database(), database()
        traces = []
        new.set_trace_callback(traces.append)
        for db, opt in [(old, False), (new, True)]:
            load_batch(db, map(json.dumps, rows()), ['A','B'], lambda: None,
                       compact=True, batch_commit=opt)
        for table, order in [('modules','name'),('declarations','id,owner')]:
            self.assertEqual(old.execute(f'SELECT * FROM {table} ORDER BY {order}').fetchall(),
                             new.execute(f'SELECT * FROM {table} ORDER BY {order}').fetchall())
        self.assertEqual(sum(sql == 'COMMIT' for sql in traces), 1)
        self.assertFalse(new.in_transaction)
        old.close(); new.close()

    def test_truncated_batch_rolls_back_even_earlier_complete_module(self):
        db = database()
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            load_batch(db, map(json.dumps, rows()[:-1]), ['A','B'], lambda: None,
                       batch_commit=True)
        self.assertEqual(db.execute('SELECT name FROM modules WHERE indexed=1').fetchall(),
                         [('prior',)])
        self.assertEqual(db.execute('SELECT * FROM declarations').fetchall(), [])
        self.assertFalse(db.in_transaction)
        db.close()

    def test_budget_exception_rolls_back_batch_and_preserves_original_error(self):
        db = database()
        def interrupted():
            yield from map(json.dumps, rows()[:3])
            raise RuntimeError('original budget stop')
        with self.assertRaisesRegex(RuntimeError, 'original budget stop'):
            load_batch(db, interrupted(), ['A','B'], lambda: None, batch_commit=True)
        self.assertEqual(db.execute('SELECT name FROM modules WHERE indexed=1').fetchall(),
                         [('prior',)])
        self.assertEqual(db.execute('SELECT * FROM declarations').fetchall(), [])
        db.close()

    def test_unrelated_open_transaction_is_not_committed(self):
        db = database()
        db.execute("INSERT INTO modules VALUES ('unrelated',0,NULL)")
        with self.assertRaisesRegex(ValueError, 'clean transaction'):
            load_batch(db, map(json.dumps, rows()), ['A','B'], lambda: None, batch_commit=True)
        self.assertTrue(db.in_transaction)
        db.rollback()
        self.assertIsNone(db.execute("SELECT name FROM modules WHERE name='unrelated'").fetchone())
        db.close()
