from flask import Flask, request, jsonify, render_template
import requests
import socket
import ipaddress
from urllib.parse import urlparse
import urllib3

# 🔕 Disable SSL warnings (for demo)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)

# 📊 Logs storage
logs = []


# 🔐 SSRF Protection Function
def is_safe_url(url):
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname

        if parsed.scheme not in ["http", "https"]:
            return False, "Invalid protocol"

        if hostname in ["localhost", "127.0.0.1"]:
            return False, "Localhost blocked"

        ip = socket.gethostbyname(hostname)
        ip_obj = ipaddress.ip_address(ip)

        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved:
            return False, "Private/internal IP blocked"

        return True, ""

    except Exception as e:
        return False, str(e)


# 🏠 Home Route
@app.route("/")
def home():
    return render_template("index.html")


# 🚀 Fetch API
@app.route("/fetch", methods=["POST"])
def fetch():
    url = request.json.get("url")

    is_safe, msg = is_safe_url(url)

    # ❌ Block SSRF
    if not is_safe:
        logs.append({"url": url, "status": "Blocked"})
        return jsonify({
            "status": "Blocked",
            "error": msg,
            "type": "ssrf"
        })

    try:
        response = requests.get(
            url,
            timeout=5,
            verify=False,          # 🔥 FIX SSL ISSUE
            allow_redirects=False  # 🔐 prevent redirect SSRF
        )

        logs.append({"url": url, "status": "Allowed"})

        return jsonify({
            "status": "OK",
            "data": response.text[:300],
            "type": "success"
        })

    except Exception as e:
        logs.append({"url": url, "status": "Error"})
        return jsonify({
            "status": "Error",
            "error": str(e),
            "type": "network"
        })


# 📊 Logs API
@app.route("/logs")
def get_logs():
    return jsonify(logs)


# ▶️ Run Server
if __name__ == "__main__":
    app.run(debug=True, port=5000)