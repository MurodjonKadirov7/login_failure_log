# Copyright todoo.uz. License LGPL-3.
{
    'name': 'Failed Login Log | Login Attempts History with IP and Reason',
    'version': '18.0.1.0.1',
    'category': 'Extra Tools',
    'summary': 'Failed login log: every failed login attempt in a list inside Odoo with the login typed, '
               'the reason (wrong password, no such login, archived user, blocked after too many attempts), '
               'IP address and browser, plus a Did you mean suggestion; login attempts history for administrators',
    'description': """
Failed Log-in Journal
=====================
Odoo writes failed log-ins only to the server log, which administrators
usually cannot open. This module keeps them in Odoo:
Settings > Users & Companies > Failed Log-ins.

For every failed attempt:

* the login as typed, and the user it belongs to (if any);
* why it failed: no such login, wrong password, archived user, or blocked for a
  while after too many attempts;
* for a login that does not exist, the existing login it most resembles
  ("Did you mean"), e.g. *john* -> *john.smith*;
* IP address, browser, web or API.

The user form gets a *Failed Log-ins* button for administrators.
Records older than 90 days are removed every night (system parameter
``login_failure_log.retention_days``, 0 keeps everything).
""",
    'author': 'todoo.uz',
    'website': 'https://todoo.uz',
    'support': 'info@todoo.uz',
    'license': 'LGPL-3',
    'images': ['static/description/banner.png'],
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron.xml',
        'views/login_failure_views.xml',
        'views/res_users_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
