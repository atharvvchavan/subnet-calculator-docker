import ipaddress
import os

from flask import Flask, jsonify, render_template_string, request

# Configuration comes from environment variables
APP_NAME = os.environ.get("APP_NAME", "Subnet Calculator")
DEFAULT_CIDR = os.environ.get("DEFAULT_CIDR", "192.168.1.0/24")

app = Flask(__name__)


def calculate(text):
    """Return the details of an IPv4 network like 10.0.0.0/24."""
    interface = ipaddress.ip_interface(text.strip())  # raises ValueError if invalid
    if interface.version != 4:
        raise ValueError("Only IPv4 is supported")
    net = interface.network
    total = net.num_addresses
    normal = total > 2  # /31 and /32 have no network or broadcast address to skip
    return {
        "network": str(net),
        "netmask": str(net.netmask),
        "broadcast": str(net.broadcast_address),
        "first_usable": str(net.network_address + 1 if normal else net.network_address),
        "last_usable": str(net.broadcast_address - 1 if normal else net.broadcast_address),
        "usable_hosts": total - 2 if normal else total,
    }


# Stop at start-up, with a clear message, if the default is not valid
try:
    calculate(DEFAULT_CIDR)
except ValueError:
    raise SystemExit(f"Config error: DEFAULT_CIDR '{DEFAULT_CIDR}' is not an IPv4 network like 10.0.0.0/24")

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ name }}</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 520px; margin: 48px auto; padding: 0 16px; }
    input, button { padding: 8px; font-size: 1rem; }
    table { margin-top: 20px; border-collapse: collapse; width: 100%; }
    td { padding: 8px; border-bottom: 1px solid #ddd; }
    .error { color: #b91c1c; margin-top: 16px; }
  </style>
</head>
<body>
  <h1>{{ name }}</h1>
  <form>
    <input name="cidr" value="{{ cidr }}" aria-label="IPv4 network">
    <button>Calculate</button>
  </form>
  {% if error %}<p class="error">{{ error }}</p>{% endif %}
  {% if result %}
  <table>
    {% for label, value in result.items() %}
    <tr><td>{{ label }}</td><td>{{ value }}</td></tr>
    {% endfor %}
  </table>
  {% endif %}
</body>
</html>
"""


@app.route("/")
def home():
    cidr = request.args.get("cidr", DEFAULT_CIDR)
    result, error = None, None
    try:
        result = calculate(cidr)
    except ValueError:
        error = "Please enter an IPv4 network like 10.0.0.0/24"
    return render_template_string(PAGE, name=APP_NAME, cidr=cidr, result=result, error=error)


@app.route("/api")
def api():
    try:
        return jsonify(calculate(request.args.get("cidr", DEFAULT_CIDR)))
    except ValueError:
        return jsonify(error="invalid IPv4 network, for example 10.0.0.0/24"), 400