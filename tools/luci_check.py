"""Check ordinary LuCI login on an owned F450; no configuration writes."""
import argparse
import http.client
import ipaddress
import re
from getpass import getpass
from http.cookies import CookieError, SimpleCookie
from urllib.parse import urlencode


def check_login(host, username, password, connection_factory=http.client.HTTPConnection, *,
                verify_session=False, on_landing=None):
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
        ok = (response.status == 302 and issued and
              response.getheader("Location") == "/cgi-bin/luci/")
        if not ok or not verify_session:
            return ok
        response.read()
    finally:
        conn.close()

    # Only request the same, already observed ordinary-user landing page.
    conn = connection_factory(str(address), 80, timeout=8)
    try:
        conn.request("GET", "/cgi-bin/luci/", headers={
            "Cookie": "sysauth=" + cookie["sysauth"].value,
        })
        response = conn.getresponse()
        body = response.read(1024 * 1024).decode("utf-8", errors="replace")
        login_form = re.search(r"""name\s*=\s*["']psd["']""", body, re.I)
        title = re.search(r"<title>\s*中国电信智能网关\s*</title>", body, re.I)
        ok = response.status == 200 and bool(title) and not login_form
        if ok and on_landing is not None:
            on_landing(body)
        return ok
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.1.1")
    parser.add_argument("--username", default="useradmin")
    parser.add_argument("--verify-session", action="store_true",
                        help="Check the ordinary-user landing page after login")
    parser.add_argument("--audit", action="store_true",
                        help="Report known text labels in the ordinary-user landing page")
    args = parser.parse_args()
    if args.audit:
        from landing_audit import print_hints
    try:
        ok = check_login(args.host, args.username, getpass("Gateway password: "),
                         verify_session=args.verify_session or args.audit,
                         on_landing=print_hints if args.audit else None)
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
    if ok:
        print("Ordinary-user session verified." if args.verify_session or args.audit else
              "Expected login response received.")
    else:
        print("Expected login or session response not received; do not repeatedly retry.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
