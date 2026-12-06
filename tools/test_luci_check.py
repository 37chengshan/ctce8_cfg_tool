import unittest
from unittest.mock import Mock
from urllib.parse import parse_qs
from luci_check import check_login


class LoginTests(unittest.TestCase):
    def test_expected_response(self):
        conn = Mock()
        response = conn.getresponse.return_value
        response.status = 302
        response.getheaders.return_value = [("Set-Cookie", "sysauth=fake; path=/cgi-bin/luci/")]
        response.getheader.return_value = "/cgi-bin/luci/"
        self.assertTrue(check_login("192.168.1.1", "useradmin", "test&+", Mock(return_value=conn)))
        method, path, body, _ = conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/cgi-bin/luci"))
        self.assertEqual(parse_qs(body), {"username": ["useradmin"], "psd": ["test&+"]})
        conn.close.assert_called_once()

    def test_reject_unexpected_response(self):
        for status, headers, location in [(200, [], None), (302, [], "/cgi-bin/luci/"),
                                          (302, [("Set-Cookie", "sysauth=fake")], "http://other/")]:
            with self.subTest(status=status, location=location):
                conn = Mock()
                response = conn.getresponse.return_value
                response.status = status
                response.getheaders.return_value = headers
                response.getheader.return_value = location
                self.assertFalse(check_login("192.168.1.1", "useradmin", "test", Mock(return_value=conn)))
                conn.close.assert_called_once()

    def test_verify_session(self):
        for status, body, expected in [
            (200, "<title>中国电信智能网关</title><div>status</div>", True),
            (200, '<title>中国电信智能网关</title><input name="psd">', False),
            (302, "", False),
        ]:
            with self.subTest(status=status, expected=expected):
                login, landing = Mock(), Mock()
                response = login.getresponse.return_value
                response.status = 302
                response.getheaders.return_value = [("Set-Cookie", "sysauth=fake")]
                response.getheader.return_value = "/cgi-bin/luci/"
                landing.getresponse.return_value.status = status
                landing.getresponse.return_value.read.return_value = body.encode()
                factory = Mock(side_effect=[login, landing])
                on_landing = Mock()
                self.assertEqual(check_login("192.168.1.1", "useradmin", "test",
                                             factory, verify_session=True,
                                             on_landing=on_landing), expected)
                if expected:
                    on_landing.assert_called_once_with(body)
                else:
                    on_landing.assert_not_called()
                landing.request.assert_called_once_with(
                    "GET", "/cgi-bin/luci/", headers={"Cookie": "sysauth=fake"})
                login.close.assert_called_once()
                landing.close.assert_called_once()

    def test_reject_public_address(self):
        factory = Mock()
        with self.assertRaises(ValueError):
            check_login("8.8.8.8", "useradmin", "test", factory)
        factory.assert_not_called()

    def test_close_on_error(self):
        conn = Mock()
        conn.request.side_effect = OSError
        with self.assertRaises(OSError):
            check_login("192.168.1.1", "useradmin", "test", Mock(return_value=conn))
        conn.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
