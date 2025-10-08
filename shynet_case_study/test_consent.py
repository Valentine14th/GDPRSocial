import requests

ingress_url = "http://127.0.0.1:8000/ingress/{}/script.js"
consent_url = "http://127.0.0.1:8000/ingress/{}/consent/"
service = "7407dd77a24f43629f7eadbabb8fbb8a"

session = requests.Session()
r = session.post(ingress_url.format(service), json={}, allow_redirects=False)
assert(r.ok)
t = r.elapsed.total_seconds()
print(t)
session_uuid = r.json().get("session")
r = session.get(consent_url.format(service) + f"?session={session_uuid}&statistics=true", allow_redirects=False)
assert(r.ok)
t = r.elapsed.total_seconds()
print(t)
