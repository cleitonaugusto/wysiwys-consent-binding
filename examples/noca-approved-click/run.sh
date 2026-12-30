set -e
export DISPLAY=:99
Xvfb :99 -screen 0 1280x800x24 -nolisten tcp >/tmp/xvfb.log 2>&1 &
sleep 1; openbox >/tmp/openbox.log 2>&1 & sleep 1
D=$(mktemp -d); chmod 700 $D
( umask 077
  openssl req -x509 -newkey rsa:3072 -noenc -sha256 -days 2 -keyout $D/key.pem -out $D/cert.pem -subj /CN=localhost \
    -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth' 2>/dev/null
  python3 -c "import secrets;print(secrets.token_urlsafe(32))" > $D/token )
export NOCA_SERVICE_AUTH_TOKEN_FILE=$D/token NOCA_SERVICE_TLS_CERT_FILE=$D/cert.pem NOCA_SERVICE_TLS_KEY_FILE=$D/key.pem
cd /app/controllers && /venv/bin/python -m computer_controller.run_server >/tmp/controller.log 2>&1 &
TITLE="Approval drift fixture"
/usr/bin/python3 /exp/fixture.py /tmp/fixture.json "$TITLE" & sleep 2
/venv/bin/python /exp/experiment.py "$TITLE" || { echo "--- controller log"; tail -40 /tmp/controller.log; exit 1; }
