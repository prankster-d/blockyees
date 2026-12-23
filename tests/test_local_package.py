"""Synthetic package fixtures only. No real app, device identifier or signing data."""
from pathlib import Path
import plistlib
import tempfile
import unittest
import zipfile

from scripts.package_local import check_public_content, package


class LocalPackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = Path(temp.name) / "BlockyeesLocal.app"
        self.app.mkdir()
        self.output = self.app.parent / "fixture.zip"
        (self.app / "BlockyeesLocal").write_bytes(b"fixture")
        self.info = dict(CFBundleIdentifier="app.blockyees.localtest",
                         CFBundleExecutable="BlockyeesLocal",
                         CFBundleDisplayName="Blockyees Local",
                         CFBundleSupportedPlatforms=["iPhoneOS"],
                         UIDeviceFamily=[2], DTPlatformName="iphoneos",
                         CFBundlePackageType="APPL", MinimumOSVersion="17.0")

    def pack(self, **changes):
        (self.app / "Info.plist").write_bytes(plistlib.dumps({**self.info, **changes}))
        package(self.app, self.output)

    def test_layout(self):
        (self.app / "AppIcon76x76@2x~ipad.png").touch()
        (self.app / "Assets.car").touch()
        self.pack()
        with zipfile.ZipFile(self.output) as archive:
            self.assertEqual(set(archive.namelist()), {
                "Payload/BlockyeesLocal.app/Info.plist",
                "Payload/BlockyeesLocal.app/BlockyeesLocal",
                "Payload/BlockyeesLocal.app/AppIcon76x76@2x~ipad.png",
                "Payload/BlockyeesLocal.app/Assets.car",
            })

    def test_reject_incompatible_bundles(self):
        for change in [dict(DTPlatformName="iphonesimulator"),
                       dict(CFBundleSupportedPlatforms=["iPhoneSimulator"]),
                       dict(CFBundleIdentifier="app.blockyees.notebooks"),
                       dict(NSUbiquitousContainers={}), dict(CFBundleDocumentTypes=[]),
                       dict(UTExportedTypeDeclarations=[]), dict(MinimumOSVersion="18.0"),
                       dict(CFBundlePackageType="BNDL"),
                       dict(UIDeviceFamily=[1])]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.pack(**change)
            self.assertFalse(self.output.exists())

    def test_reject_unexpected_files(self):
        for name in (".env", ".env.local", "sample.blockyees", "folders.json",
                     "embedded.mobileprovision", "private.p12", "Local.entitlements"):
            with self.subTest(name=name):
                extra = self.app / name
                extra.touch()
                with self.assertRaises(ValueError):
                    self.pack()
                self.assertFalse(self.output.exists())
                extra.unlink()

    def test_reject_nested_content(self):
        (self.app / "_CodeSignature").mkdir()
        with self.assertRaises(ValueError):
            self.pack()

    def test_private_content_is_not_logged_or_packaged(self):
        marker = b"fixture@example.invalid"
        (self.app / "BlockyeesLocal").write_bytes(marker)
        with self.assertRaises(ValueError) as error:
            self.pack()
        self.assertNotIn(marker.decode(), str(error.exception))
        self.assertFalse(self.output.exists())

    def test_public_content_guard(self):
        check_public_content(b"/Users/runner/work/Blockyees")
        for data in (b"/Users/fixture/Documents", b"com.apple.developer.icloud-services",
                     b"api_key=" + b"x" * 12):
            with self.assertRaises(ValueError):
                check_public_content(data)

    def test_swift_symbols_and_icon_names_are_not_credentials(self):
        check_public_content(b"gHr_" + b"x" * 48)
        check_public_content(b"AppIcon60x60@2x.png")
        for marker in (b"ghr_" + b"x" * 48, b"fixture@2x.png",
                       b"AppIcon60x60@2x.png.invalid", b"AppIcon60x60@2x.png\0fixture@example.invalid"):
            with self.assertRaises(ValueError):
                check_public_content(marker)
