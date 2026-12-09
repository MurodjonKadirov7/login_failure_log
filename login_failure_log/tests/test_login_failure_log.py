from datetime import timedelta
from unittest.mock import patch

from lxml import etree

from odoo import fields
from odoo.exceptions import AccessDenied
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestLoginFailureLog(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(cls.env, 'lfl.ivanov', groups='base.group_user', password='Correct-Pass-1')
        cls.archived = new_test_user(cls.env, 'lfl.archived', groups='base.group_user', password='Correct-Pass-1')
        cls.archived.active = False
        cls.johnsmith = new_test_user(cls.env, 'qwlfl.zyxjohnsmith', groups='base.group_user')
        cls.Failure = cls.env['res.users.login.failure']

    def setUp(self):
        super().setUp()
        # The journal writes through its own cursor: keep it inside the test transaction.
        # 20: registry_enter_test_mode() yo'q, kontekst menejer (odoo/tests/common.py:1490)
        self.enterContext(self.registry_test_mode())

    def _fail(self, login, password="nope"):
        # Not self.assertRaises: it rolls back a savepoint, journal row included.
        try:
            self.env["res.users"].authenticate(
                {"type": "password", "login": login, "password": password}, {"interactive": False})
        except AccessDenied:
            pass
        else:
            self.fail("log-in unexpectedly succeeded")
        return self.Failure.search([('login', '=', login)], limit=1)

    def test_wrong_password(self):
        rec = self._fail('lfl.ivanov')
        self.assertEqual(rec.reason, 'wrong_password')
        self.assertEqual(rec.user_id, self.user)
        self.assertEqual(rec.source, 'api')
        self.assertFalse(rec.suggested_user_id)
        self.assertEqual(self.user.login_failure_count, 1)

    def test_unknown_login_suggests_real_one(self):
        rec = self._fail('JOHNSMITH_lfl')
        self.assertEqual(rec.reason, 'unknown_login')
        self.assertFalse(rec.user_id)
        # typo of an existing login
        rec = self._fail('lfl.ivanof')
        self.assertEqual(rec.suggested_user_id, self.user)
        # a part of the login typed alone
        self.assertEqual(self.Failure._suggest_user('zyxjohnsmith'), self.johnsmith)
        self.assertFalse(self.Failure._suggest_user('zz'))

    def test_archived_user(self):
        rec = self._fail('lfl.archived', 'Correct-Pass-1')
        self.assertEqual(rec.reason, 'archived')
        self.assertEqual(rec.user_id, self.archived)

    def test_success_not_logged(self):
        self.env['res.users'].authenticate(
            {'type': 'password', 'login': 'lfl.ivanov', 'password': 'Correct-Pass-1'}, {'interactive': False})
        self.assertFalse(self.Failure.search([('login', '=', 'lfl.ivanov')]))

    def test_journal_error_does_not_break_login_refusal(self):
        with patch.object(type(self.env['res.users.login.failure']), 'create', side_effect=ValueError('boom')), \
                self.assertLogs('odoo.addons.login_failure_log.models.res_users', 'ERROR'):
            self._fail('lfl.ivanov')

    def test_gc(self):
        rec = self._fail('lfl.ivanov')
        rec.date = fields.Datetime.now() - timedelta(days=91)
        fresh = self._fail('lfl.archived')
        self.Failure._gc_old_failures()
        self.assertFalse(rec.exists())
        self.assertTrue(fresh.exists())
        self.env['ir.config_parameter'].set_int('login_failure_log.retention_days', 0)
        fresh.date = fields.Datetime.now() - timedelta(days=400)
        self.Failure._gc_old_failures()
        self.assertTrue(fresh.exists())


@tagged('post_install', '-at_install')
class TestLoginFailureLogWeb(HttpCase):

    def test_web_login_form(self):
        new_test_user(self.env, 'lfl.web', groups='base.group_user', password='Correct-Pass-1')
        csrf = etree.fromstring(self.url_open('/web/login').content, etree.HTMLParser()).xpath('//input[@name="csrf_token"]')[0].get('value')
        self.url_open('/web/login', data={
            'login': 'lfl.web', 'password': 'wrong', 'csrf_token': csrf,
        })
        rec = self.env['res.users.login.failure'].search([('login', '=', 'lfl.web')])
        self.assertEqual(len(rec), 1)
        self.assertEqual((rec.reason, rec.source), ('wrong_password', 'web'))
        self.assertTrue(rec.ip_address)
