import datetime
import logging
from datetime import timedelta

from odoo import SUPERUSER_ID, api, fields, models
from odoo.exceptions import AccessDenied
from odoo.http import request

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    login_failure_count = fields.Integer(
        compute='_compute_login_failure_count', groups='base.group_system')

    def _compute_login_failure_count(self):
        counts = dict(self.env['res.users.login.failure']._read_group(
            [('user_id', 'in', self.ids)], ['user_id'], ['__count']))
        for user in self:
            user.login_failure_count = counts.get(user, 0)

    def action_view_login_failures(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('login_failure_log.action_login_failure')
        action['domain'] = [('user_id', '=', self.id)]
        action['context'] = {}
        return action

    # 18: _login classmethod, muhitsiz va o'z kursorini ochadi (base/models/res_users.py:933-940);
    # core auth_ldap ham shunday override qiladi (auth_ldap/models/res_users.py:13-16).
    @classmethod
    def _login(cls, db, credential, user_agent_env):
        attempts = cls._login_failure_attempts()
        try:
            return super()._login(db, credential, user_agent_env=user_agent_env)
        except AccessDenied:
            try:
                cls._record_login_failure(credential, user_agent_env, attempts)
            except Exception:
                # Never let the journal break the log-in page.
                _logger.exception("Could not record a failed log-in")
            raise

    @classmethod
    def _login_failure_attempts(cls):
        # Urinishdan OLDINGI holat (base/models/res_users.py:1379-1386); cooldown'ni
        # jurnal kursorida baholaymiz, chunki bu yerda muhit yo'q.
        if not request:
            return None
        failures_map = getattr(cls.pool, '_login_failures', None) or {}
        return failures_map.get(request.httprequest.remote_addr, (0, datetime.datetime.min))

    @classmethod
    def _record_login_failure(cls, credential, user_agent_env, attempts):
        login = (credential or {}).get('login') or ''
        ip = request.httprequest.remote_addr if request else False
        agent = request.httprequest.user_agent.string[:256] if request else False
        source = 'api' if (user_agent_env or {}).get('interactive') is False else 'web'
        # The log-in transaction is rolled back after the refusal: write in our own.
        with cls.pool.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            Users = env['res.users']
            Failure = env['res.users.login.failure']
            on_cooldown = bool(attempts and Users._on_login_cooldown(*attempts))
            user = Users.with_context(active_test=False).search(
                Users._get_login_domain(login), order=Users._get_login_order(), limit=1) if login else Users
            if on_cooldown:
                reason = 'cooldown'
                # A blocked IP retrying in a loop: one row a minute is enough.
                if Failure.search_count([
                    ('reason', '=', 'cooldown'), ('ip_address', '=', ip), ('login', '=', login),
                    ('date', '>=', fields.Datetime.now() - timedelta(minutes=1)),
                ], limit=1):
                    return
            elif not user:
                reason = 'unknown_login'
            elif not user.active:
                reason = 'archived'
            else:
                reason = 'wrong_password'
            Failure.create({
                'login': login,
                'user_id': user.id,
                'reason': reason,
                'suggested_user_id': Failure._suggest_user(login).id if reason == 'unknown_login' else False,
                'ip_address': ip,
                'user_agent': agent,
                'source': source,
            })
