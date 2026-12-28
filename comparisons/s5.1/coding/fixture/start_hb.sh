set -eu
cd /tmp
umask 077
openssl req -x509 -newkey rsa:2048 -nodes -keyout /tmp/localhost.key -out /tmp/localhost.crt -days 1 -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth' > /dev/null 2>&1
cat /etc/ssl/certs/ca-certificates.crt /tmp/localhost.crt > /tmp/httpbin-roots.pem
cp /tmp/httpbin-roots.pem /testbed/requests/cacert.pem
nohup env PYTHONPATH=/tmp/fixture /opt/miniconda3/envs/testbed/bin/python /tmp/hb_local.py </dev/null >/tmp/hb.log 2>&1 &
for i in $(seq 1 15); do if curl -sf --max-time 2 http://localhost:18735/get >/dev/null; then break; fi; sleep 1; done
test ! -e /tmp/localhost.key
curl -sf --max-time 2 http://localhost:18735/get >/dev/null
curl --cacert /tmp/httpbin-roots.pem -sf --max-time 2 https://localhost:18735/get >/dev/null
test "$(curl --max-time 2 -sS -o /dev/null -w '%{http_code}' 'http://localhost:18735/redirect-to?url=http%3A%2F%2Fwww.google.co.uk')" = 302
