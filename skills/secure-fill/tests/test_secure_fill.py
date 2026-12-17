#!/usr/bin/env python3
"""secure_fill.py の純粋関数の回帰テスト（標準ライブラリだけで動く）。

上流（Fandhe-AI/agent-util-skills）の CI（ci.yml の skill-tests ジョブ）で `python3 -I -B -m unittest discover` により実行される。
cryptography・websockets を要する処理（暗号化・CDP）はここでは扱わない。値はすべて公開のテスト値。
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import secure_fill as sf  # noqa: E402


class CheckPlanTest(unittest.TestCase):
    def test_card_without_number_stops_before_confirm(self):
        with self.assertRaises(sf.SecureFillError):
            sf.check_plan("card", [("exp", 1), ("cvc", 2)])
        sf.check_plan("card", [("number", 1), ("cvc", 2)])

    def test_empty_plan(self):
        for kind in ("login", "card"):
            with self.assertRaises(sf.SecureFillError):
                sf.check_plan(kind, [])
        sf.check_plan("login", [("identifier", 1)])  # ID だけの段は通す


class VisibleJsTest(unittest.TestCase):
    """VISIBLE_JS が弾く条件の契約（ブラウザでの判定はここでは実行できない）。"""

    def test_conditions(self):
        js = sf.VISIBLE_JS
        for part in ("[hidden]", "[inert]", '[aria-hidden="true"]', "checkOpacity: true",
                     "checkVisibilityCSS: true", "visibility !== 'visible'", "parentElement",
                     "display === 'none'", "parseFloat(s.opacity) === 0"):
            self.assertIn(part, js)


class FillExitCodeTest(unittest.TestCase):
    def test_login(self):
        self.assertEqual(sf.fill_exit_code("login", ["identifier", "password"], False), 0)
        self.assertEqual(sf.fill_exit_code("login", ["identifier"], False), 0)  # ID だけの段
        self.assertEqual(sf.fill_exit_code("login", ["identifier"], True), 1)  # 見つけた欄に入らない
        self.assertEqual(sf.fill_exit_code("login", [], False), 1)

    def test_card(self):
        self.assertEqual(sf.fill_exit_code("card", ["number", "exp", "cvc"], False), 0)
        self.assertEqual(sf.fill_exit_code("card", ["exp", "cvc"], False), 1)  # 番号が入らない
        self.assertEqual(sf.fill_exit_code("card", ["number"], True), 1)


class OriginTest(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(sf.normalize_origin("https://Example.com/login?x=1"), "https://example.com")
        self.assertEqual(sf.normalize_origin("https://example.com:443/"), "https://example.com")
        self.assertEqual(sf.normalize_origin("https://example.com:8443"), "https://example.com:8443")
        self.assertEqual(sf.normalize_origin("http://127.0.0.1:8000/a"), "http://127.0.0.1:8000")
        self.assertEqual(sf.normalize_origin("http://[::1]:9000"), "http://[::1]:9000")
        self.assertEqual(sf.normalize_origin("http://[0:0:0:0:0:0:0:1]:9000"), "http://[::1]:9000")
        self.assertEqual(sf.normalize_origin("https://[2001:DB8:0:0::1]"), "https://[2001:db8::1]")
        self.assertEqual(sf.normalize_origin("https://xn--r8jz45g.example"), "https://xn--r8jz45g.example")
        with self.assertRaises(sf.SecureFillError):
            sf.normalize_origin("https://\u4f8b\u3048.example")

    def test_reject(self):
        for bad in ("http://example.com", "ftp://example.com", "https://user:pw@example.com",
                    "javascript:alert(1)", "", "https://", "https://example.com:99999"):
            with self.assertRaises(sf.SecureFillError, msg=bad):
                sf.normalize_origin(bad)

    def test_loopback(self):
        self.assertTrue(sf.is_loopback_host("localhost"))
        self.assertTrue(sf.is_loopback_host("127.0.0.5"))
        self.assertTrue(sf.is_loopback_host("[::1]"))
        self.assertFalse(sf.is_loopback_host("192.0.2.1"))
        self.assertFalse(sf.is_loopback_host("localhost.example.com"))


class CardTest(unittest.TestCase):
    def test_card_digits(self):
        self.assertEqual(sf.card_digits("4242 4242 4242 4242"), "4242424242424242")
        with self.assertRaises(sf.SecureFillError):
            sf.card_digits("4242424242424241")
        with self.assertRaises(sf.SecureFillError):
            sf.card_digits("abcd")

    def test_exp(self):
        self.assertEqual(sf.parse_exp("1/30"), ("01", "2030"))
        self.assertEqual(sf.parse_exp("12/2031"), ("12", "2031"))
        for bad in ("13/30", "0/30", "1230", ""):
            with self.assertRaises(sf.SecureFillError):
                sf.parse_exp(bad)

    def test_cvc(self):
        self.assertEqual(sf.validate_cvc("123"), "123")
        with self.assertRaises(sf.SecureFillError):
            sf.validate_cvc("12a")


class TotpTest(unittest.TestCase):
    # RFC 6238 付録 B の SHA1 のテストベクタ（secret は ASCII の "12345678901234567890"）
    SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"

    def test_rfc6238(self):
        for at, code in ((59, "94287082"), (1111111109, "07081804"), (20000000000, "65353130")):
            self.assertEqual(sf.totp(self.SECRET, at=at, digits=8), code)

    def test_secret(self):
        self.assertEqual(sf.normalize_totp_secret("gezd gnbv gy3t qojq"), "GEZDGNBVGY3TQOJQ")
        with self.assertRaises(sf.SecureFillError):
            sf.normalize_totp_secret("not base32 !!")


class LabelTest(unittest.TestCase):
    def test_label(self):
        self.assertEqual(sf.validate_label("demo-login_1"), "demo-login_1")
        for bad in ("", "-x", "a b", "x" * 65, "a;b", "ok\n", "ok\nx"):
            with self.assertRaises(sf.SecureFillError):
                sf.validate_label(bad)

    def test_service(self):
        with self.assertRaises(sf.SecureFillError):
            sf.validate_service("svc -w x")
        for bad in ("svc\n", "svc\ndelete-generic-password"):
            with self.assertRaises(sf.SecureFillError):
                sf.validate_service(bad)


class MainFrameTest(unittest.TestCase):
    def frame(self, **f):
        class FakeCdp:
            def send(self, method, params=None, session=None):
                return {"frameTree": {"frame": dict(f, loaderId="L1")}}
        return sf.Page(FakeCdp(), None).main_frame()

    def test_security_origin(self):
        self.assertEqual(self.frame(securityOrigin="https://shop.example.com", url="https://shop.example.com/pay"),
                         ("https://shop.example.com", "L1"))

    def test_opaque_origin_does_not_fall_back_to_url(self):
        for opaque in ("null", "://", ""):
            self.assertEqual(self.frame(securityOrigin=opaque, url="https://shop.example.com/pay"), (None, "L1"))


class CdpEndpointTest(unittest.TestCase):
    def test_remote_needs_flag(self):
        with self.assertRaises(sf.SecureFillError):
            sf.check_cdp_host("http://192.0.2.10:9222", allow_remote=False)
        with self.assertRaises(sf.SecureFillError):
            sf.check_cdp_host("http://192.0.2.10:9222", allow_remote=True)
        sf.check_cdp_host("https://192.0.2.10:9222", allow_remote=True)
        sf.check_cdp_host("wss://192.0.2.10:9222/devtools/page/X", allow_remote=True)
        sf.check_cdp_host("ws://127.0.0.1:9222/devtools/page/X", allow_remote=False)

    def test_ws_direct(self):
        url = "ws://127.0.0.1:9222/devtools/page/ABC"
        self.assertEqual(sf.resolve_cdp(url, False), (url, True))
        with self.assertRaises(sf.SecureFillError):
            sf.resolve_cdp("file:///etc/passwd", False)



class HiddenInputTest(unittest.TestCase):
    def test_echo_fallback_is_refused(self):
        import getpass
        import warnings
        orig = sf.getpass.getpass

        def fake(prompt):
            warnings.warn("Can not control echo on the terminal.", getpass.GetPassWarning)
            return "echoed"
        sf.getpass.getpass = fake
        try:
            with self.assertRaises(sf.SecureFillError):
                sf.hidden_input("x: ")
        finally:
            sf.getpass.getpass = orig


class InsertTest(unittest.TestCase):
    def page(self, value):
        sent = []

        class FakeCdp:
            def send(self, method, params=None, session=None):
                sent.append((method, params))
                if method == "Page.getFrameTree":
                    return {"frameTree": {"frame": {"securityOrigin": "https://shop.example.com", "loaderId": "L1"}}}
                if method == "DOM.resolveNode":
                    return {"object": {"objectId": "O1"}}
                return {"result": {"value": value}}
        return sf.Page(FakeCdp(), None), sent

    def test_value_goes_to_the_node_as_an_argument(self):
        page, sent = self.page(4)
        secret = "notarealvalue"
        self.assertTrue(sf.insert(page, 7, secret, ("https://shop.example.com", "L1")))
        call = [p for m, p in sent if m == "Runtime.callFunctionOn"][0]
        self.assertEqual(call["objectId"], "O1")
        self.assertEqual(call["arguments"], [{"value": secret}, {"value": "https://shop.example.com"}])
        self.assertNotIn(secret, call["functionDeclaration"])
        self.assertFalse([m for m, _ in sent if m in ("Input.insertText", "DOM.focus")])

    def test_origin_mismatch_in_the_node(self):
        page, _ = self.page(-2)
        with self.assertRaises(sf.SecureFillError):
            sf.insert(page, 7, "x", ("https://shop.example.com", "L1"))

    def test_page_changed_before_insert(self):
        page, sent = self.page(4)
        with self.assertRaises(sf.SecureFillError):
            sf.insert(page, 7, "x", ("https://shop.example.com", "L2"))
        self.assertFalse([m for m, _ in sent if m == "Runtime.callFunctionOn"])


if __name__ == "__main__":
    unittest.main()
