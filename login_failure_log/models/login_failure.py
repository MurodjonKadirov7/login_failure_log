import difflib
from datetime import timedelta

from odoo import api, fields, models


class ResUsersLoginFailure(models.Model):
    _name = 'res.users.login.failure'
    _description = 'Failed Log-in'
    _order = 'date desc, id desc'
    _rec_name = 'login'

    date = fields.Datetime(default=fields.Datetime.now, readonly=True, index=True)
    login = fields.Char(string='Login typed', readonly=True, index=True)
    user_id = fields.Many2one(
        'res.users', string='User', readonly=True, ondelete='cascade', index=True,
        context={'active_test': False},
        help="The user whose login was typed. Empty when no user has this login.")
    reason = fields.Selection([
        ('unknown_login', 'No such login'),
        ('wrong_password', 'Wrong password'),
        ('archived', 'Archived user'),
        ('cooldown', 'Too many attempts, blocked for a while'),
    ], readonly=True, required=True)
    suggested_user_id = fields.Many2one(
        'res.users', string='Did you mean', readonly=True, ondelete='set null',
        help="For a login that does not exist: the existing login that looks most like it.")
    ip_address = fields.Char(string='IP address', readonly=True, index=True)
    user_agent = fields.Char(string='Browser', readonly=True)
    source = fields.Selection([('web', 'Web'), ('api', 'API')], readonly=True, default='web')

    @api.model
    def _suggest_user(self, login):
        """The active internal or portal user whose login looks most like ``login``."""
        typed = (login or '').strip().lower()
        if len(typed) < 3:
            return self.env['res.users']
        users = self.env['res.users'].search([])
        by_login = {u.login.lower(): u for u in users if u.login}
        # A part of the real login typed alone (e.g. the first name).
        containing = [l for l in by_login if typed in l]
        if len(containing) == 1:
            return by_login[containing[0]]
        close = difflib.get_close_matches(typed, list(by_login), n=1, cutoff=0.75)
        return by_login[close[0]] if close else self.env['res.users']

    @api.model
    def _gc_old_failures(self):
        # 20: get_param yo'q, turli get_* (base/models/ir_config_parameter.py:108)
        days = self.env['ir.config_parameter'].sudo().get_int('login_failure_log.retention_days', 90)
        if days > 0:
            self.search([('date', '<', fields.Datetime.now() - timedelta(days=days))]).unlink()
