"""Check ordinary LuCI login on an owned F450; no configuration writes."""
import argparse
import http.client
import ipaddress
from getpass import getpass
from http.cookies import CookieError, SimpleCookie
from urllib.parse import urlencode


def check_login(host, username, password, connection_factory=http.client.HTTPConnection):
    address = ipaddress.IPv4Address(host)
    if not any(address in ipaddress.IPv4Network(net) for net in
               ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("Use a local private IPv4 address")
    conn = connection_factory(str(address), 80, timeout=8)
    origin = f"http://{address}"
    try:
        conn.request("POST", "/cgi-bin/luci", urlencode({
            "username": username, "psd": password,
        }), {"Content-Type": "application/x-www-form-urlencoded",
             "Origin": origin, "Referer": origin + "/cgi-bin/luci"})
        response = conn.getresponse()
        cookie = SimpleCookie()
        for key, value in response.getheaders():
            if key.lower() == "set-cookie":
                cookie.load(value)
        issued = bool("sysauth" in cookie and cookie["sysauth"].value)
        return (response.status == 302 and issued and
                response.getheader("Location") == "/cgi-bin/luci/")
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.1.1")
    parser.add_argument("--username", default="useradmin")
    args = parser.parse_args()
    try:
        ok = check_login(args.host, args.username, getpass("Gateway password: "))
    except (OSError, ValueError, http.client.HTTPException, CookieError) as exc:
        # Never print the exception message: malformed responses may contain secrets.
        errno = getattr(exc, "errno", None)
        detail = f" (errno={errno})" if isinstance(errno, int) else ""
        print(f"Login check could not complete: {type(exc).__name__}{detail}.")
        if isinstance(exc, TimeoutError):
            print("Check the local route and whether the gateway responds on port 80.")
        elif isinstance(exc, OSError):
            print("Check local network connectivity and firewall rules.")
        elif isinstance(exc, (http.client.HTTPException, CookieError)):
            print("The gateway returned an unexpected or malformed HTTP response.")
        else:
            print("Check the local IPv4 address and request parameters.")
        return 2
    print("Expected login response received." if ok else
          "Expected login response not received; do not repeatedly retry.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
