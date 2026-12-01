# Sending updates from your own server

HoldPaste asks one small file, `update.json`, whether a newer version exists. It looks in two places, in this order
(`UPDATE_URLS` in `holdpaste/config.py`):

1. **Your own server (VPS)**: `https://holdpaste.nettfreedaily.xyz/holdpaste/update.json`
2. **GitHub** (a fallback): `update/update.json` in the repository, read through `raw.githubusercontent.com`

Both carry the same **signed** notice. If GitHub ever disappears, the server alone keeps working, and the other way round.
Installed apps never need to be reinstalled to receive an update.

## Why nobody can fake an update

- The notice is signed with a private key that lives only on your own computer (`holdpaste-update-private.key`).
  The app contains the public half. A notice without a valid signature is thrown away.
- The new exe is only used if its SHA-256 matches the value inside the signed notice.
- Even someone who breaks into the VPS or the GitHub account cannot make apps install a different file.
- Nothing is installed unless the user presses **Update now**.

## One-time setup

### 1. The signing key (on your own computer)

```
python tools/setup_keys.py
```

It creates `holdpaste-update-private.key` and writes the public key into `holdpaste/config.py`. Back the key file up
(USB stick or password manager) and never upload it. If it is lost, installed apps can no longer be updated automatically.

### 2. The web server (on the VPS, once)

Give HoldPaste its **own name and own folder**, so nothing that already runs on the server is touched.
In Cloudflare add an `A` record `holdpaste` pointing to the VPS, "DNS only" (grey cloud; the orange proxy would see the visitors' IP addresses).
Then, as root on the VPS (nginx):

```
# a copy of the nginx settings first, just in case
cp -a /etc/nginx /root/nginx-backup-$(date +%F)

mkdir -p /var/www/holdpaste-site/holdpaste

# 1) only the port-80 block of nginx.conf.example, needed to get the certificate
cat > /etc/nginx/conf.d/holdpaste-updates.conf <<'CONF'
server {
    listen 80;
    listen [::]:80;
    server_name holdpaste.nettfreedaily.xyz;
    root /var/www/holdpaste-site;
    access_log off;
    location ^~ /.well-known/acme-challenge/ { default_type "text/plain"; }
    location / { return 301 https://$host$request_uri; }
}
CONF
nginx -t && systemctl reload nginx

# 2) the certificate (certonly changes no nginx file)
certbot certonly --webroot -w /var/www/holdpaste-site -d holdpaste.nettfreedaily.xyz
```

3) Copy the whole [`nginx.conf.example`](nginx.conf.example) over `/etc/nginx/conf.d/holdpaste-updates.conf`, then `nginx -t && systemctl reload nginx`.
If `nginx -t` complains, nothing was reloaded: remove `holdpaste-updates.conf` and reload again, the other sites are unaffected.

**Caddy** instead of nginx: put [`Caddyfile.example`](Caddyfile.example) into your Caddyfile and `sudo systemctl reload caddy` (HTTPS is automatic).

Both examples keep **no access logs**, as [`PRIVACY.md`](../PRIVACY.md) promises.

### 3. A limited upload user (recommended instead of `root`)

On the VPS:

```
sudo adduser --disabled-password --gecos "" hpdeploy
sudo chown -R hpdeploy: /var/www/holdpaste-site
sudo -u hpdeploy mkdir -m 700 /home/hpdeploy/.ssh
```

On your computer, in Git Bash (once), then paste the printed public key into `/home/hpdeploy/.ssh/authorized_keys` on the VPS:

```
ssh-keygen -t ed25519 -f ~/.ssh/holdpaste_deploy
cat ~/.ssh/holdpaste_deploy.pub
```

(`ssh-copy-id -i ~/.ssh/holdpaste_deploy.pub hpdeploy@YOUR.VPS.IP` does the same if it is available.)

## Send an update (every time)

1. Raise `VERSION` in `holdpaste/config.py` and add a section to `CHANGELOG.md`.
2. Build and test: `bash tools/build_local.sh` (result: `dist/HoldPaste.exe`).
3. Make the signed notice and the upload folder:

   ```
   python tools/publish_update.py --from server --exe dist/HoldPaste.exe --notes "Faster panel\nBug fixes"
   ```

4. Upload (the exe first, `update.json` last):

   ```
   HP_SSH=hpdeploy@YOUR.VPS.IP HP_DIR=/var/www/holdpaste-site/holdpaste bash tools/upload_vps.sh
   ```

   If you made the separate key above, add `HP_KEY=~/.ssh/holdpaste_deploy` in front.
5. Check: `curl -s https://holdpaste.nettfreedaily.xyz/holdpaste/update.json`
6. Optional, keeps the GitHub fallback current: `git add update && git commit -m "update notice" && git push`

By default old versions pause 10 days after each user first sees the notice (counted per user, so not everyone on the same day). Add `--optional` in step 3 if an update should never pause anything.

## What the notice contains

| field | meaning |
|---|---|
| `version` | the new version. Users on an older version see the notice. |
| `published` | when you released it (UTC). |
| `title`, `notes` | text for the box. One string, or one string per language code (`en`, `es`, `ru`, ...). |
| `url` | the page behind the "Download" button. Must start with one of `ALLOWED_LINK_PREFIXES` in `config.py`. |
| `download` | direct link to the new exe. Enables **Update now**. Same address rule. |
| `sha256` | checksum of that exe. Without it the file is never offered. |
| `required` | `true` (default) pauses old versions after `grace_days`; `false` never pauses. |
| `grace_days`, `notice_days` | days from a user's first sight until old versions pause (3 to 60, default 10) and days during which the box pops up every other day (default 10). |
| `signature` | added by `publish_update.py`. Never edit `update.json` by hand; run the tool again. |

## What users see

1. A box with your notes every other day for `notice_days`. A banner in the main window with **Details** and **Update now**.
2. **Update now** downloads the file, checks it, replaces the exe and restarts. On any problem nothing is changed and the browser download is offered.
3. After `grace_days` from their first sight, old versions open only once updated; users on the new version are never affected.

## Cancel or change

- **Withdraw a notice:** delete `update.json` from the server (and from `update/` in the repository). A 404 clears it in the apps.
- **Give more time:** publish again with a new `published` time and a bigger `--grace-days`.
- **Another server later:** `python tools/set_server.py new.example.org`, build, and publish the next update from the **old** address one last time
  so installed apps pick up the build that knows the new address. Keep the old address (or GitHub) alive until then.

## For anyone who forks this project

Run `python tools/set_owner.py YOUR-GITHUB-NAME` and `python tools/set_server.py updates.yourdomain.org`, create your own key
with `python tools/setup_keys.py`, and follow the same steps. Your apps then trust only **your** key and **your** server.
