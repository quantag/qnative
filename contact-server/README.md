# Contact form backend for qnative.site

`server.js` is a small Node.js service without dependencies. Apache forwards `POST /api/contact` from the
site to it, and it appends each message to `/var/lib/qnative-contact/messages.csv`
(time UTC, first name, last name, email, message, IP, user agent; opens in Excel).

Spam protection: hidden honeypot field, minimum fill time, same-site Origin, size limit, 5 messages per IP per hour.

## Install once on the server

```bash
sudo mkdir -p /opt/qnative-contact
sudo curl -fsSL -o /opt/qnative-contact/server.js \
  https://raw.githubusercontent.com/quantag/qnative/website/contact-server/server.js
sudo curl -fsSL -o /etc/systemd/system/qnative-contact.service \
  https://raw.githubusercontent.com/quantag/qnative/website/contact-server/qnative-contact.service
sudo systemctl daemon-reload && sudo systemctl enable --now qnative-contact
```

If `node` is not at `/usr/bin/node` (check with `which node`), change `ExecStart` in the service file.

In the Apache `<VirtualHost *:443>` of qnative.site add one line, then reload:

```apache
ProxyPass /api/contact http://127.0.0.1:8787/
```

```bash
sudo a2enmod proxy proxy_http && sudo systemctl reload apache2
```

## Check and read

```bash
curl -s -X POST https://qnative.site/api/contact -d "firstName=Test&lastName=Test&email=t@t.de&message=test from ssh"
# {"ok":true}
sudo cat /var/lib/qnative-contact/messages.csv
journalctl -u qnative-contact -n 20      # service log
```

To update the service later, repeat the first `curl` and run `sudo systemctl restart qnative-contact`.
