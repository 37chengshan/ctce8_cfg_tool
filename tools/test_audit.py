import tempfile
import unittest
from pathlib import Path
from cfg_check import PREFIX, inspect_file
from landing_audit import landing_hints


class LandingAuditTests(unittest.TestCase):
    def test_known_labels(self):
        hints = landing_hints("<nav>存储管理</nav><div>设备信息</div><a>配置备份</a>")
        self.assertTrue(hints["usb_storage"])
        self.assertTrue(hints["device_status"])
        self.assertTrue(hints["backup_text"])
        self.assertFalse(hints["wan_status"])

    def test_script_and_attributes_not_counted(self):
        hints = landing_hints('<script>配置备份</script><style>配置导出</style>'
                              '<template>配置备份</template><div title="配置备份">存储设置</div>')
        self.assertFalse(hints["backup_text"])
        self.assertTrue(hints["usb_storage"])

    def test_no_raw_page_values(self):
        result = landing_hints("<p>secret-marker</p>")
        self.assertNotIn("secret-marker", str(result))
        self.assertFalse(any(result.values()))


class ConfigHeaderTests(unittest.TestCase):
    def test_known_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.cfg"
            p.write_bytes(PREFIX + b"fixture")
            self.assertTrue(inspect_file(p))

    def test_truncated_or_different(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "test.cfg"
            for data in (PREFIX[:-1], b"bad", b""):
                p.write_bytes(data)
                self.assertFalse(inspect_file(p))

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                inspect_file(Path(tmp) / "missing.cfg")


if __name__ == "__main__":
    unittest.main()
