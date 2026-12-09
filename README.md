# Failed Login Log

A free Odoo 18 module: every failed login in a list inside Odoo, with the
login typed, why it failed, the IP address and the browser.

![Failed Login Log](login_failure_log/static/description/banner.png)

Odoo writes failed logins only to the server log, which administrators usually
cannot open. This module keeps them in **Settings > Users & Companies > Failed
Log-ins**:

- the login as typed, and the user it belongs to (if any);
- the reason: no such login, wrong password, archived user, or too many attempts
  (Odoo's own log-in cooldown);
- for a login that does not exist, the existing login it looks most like
  ("Did you mean"), e.g. `marta` -> `marta.lopez`;
- IP address, browser, web or API.

The user form gets a **Failed Log-ins** button for administrators. Records older
than 90 days are removed every night (system parameter
`login_failure_log.retention_days`, 0 keeps everything). The password typed is
never stored.

- Odoo 18 Community and Enterprise; depends on `base` only.
- Translations: English, Russian, Uzbek (Odoo 18 has no Uzbek language until you add it).

## Installation

Download the module from Odoo Apps, copy the `login_failure_log` folder into a
directory on your `addons_path`, restart Odoo, update the Apps list and install
**Failed Login Log**.

## Usage

1. Log in as a Settings administrator.
2. Open **Settings > Users & Companies > Failed Log-ins**, or the **Failed
   Log-ins** button on a user form.

## License

LGPL-3. See [LICENSE](LICENSE).

## Author

[todoo.uz](https://todoo.uz)
