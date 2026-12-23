"""Package only the unsigned local iPad build. No credentials or provisioning."""
import argparse
from pathlib import Path
import plistlib
import re
import stat
import zipfile


def package(app, output):
    if app.name != "BlockyeesLocal.app" or app.is_symlink():
        raise ValueError("Expected BlockyeesLocal.app")
    # Only the current target's executable, metadata and compiled icon resources.
    # Fail before opening any bundle file, including a symlinked Info.plist.
    files = sorted(app.iterdir())
    allowed = {"BlockyeesLocal", "Info.plist", "PkgInfo", "Assets.car"}
    for file in files:
        icon = re.fullmatch(r"AppIcon[0-9]+x[0-9]+(?:@[123]x)?(?:~ipad)?\.png", file.name)
        if file.is_symlink() or not file.is_file() or (file.name not in allowed and not icon):
            raise ValueError("Unexpected item in unsigned bundle")
    info = plistlib.loads((app / "Info.plist").read_bytes())
    expected = {
        "CFBundleIdentifier": "app.blockyees.localtest",
        "CFBundleExecutable": "BlockyeesLocal",
        "CFBundleDisplayName": "Blockyees Local",
        "CFBundleSupportedPlatforms": ["iPhoneOS"],
        "UIDeviceFamily": [2],
        "DTPlatformName": "iphoneos",
        "MinimumOSVersion": "17.0",
        "CFBundlePackageType": "APPL",
    }
    for key, value in expected.items():
        if info.get(key) != value:
            raise ValueError("Unexpected " + key)
    if any(key in info for key in ("NSUbiquitousContainers", "CFBundleDocumentTypes",
                                   "UTExportedTypeDeclarations")):
        raise ValueError("Local build must not own cloud containers or document types")
    executable = app / expected["CFBundleExecutable"]
    if not executable.is_file() or not executable.stat().st_size:
        raise ValueError("Missing executable")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
        for file in files:
            name = "Payload/" + file.relative_to(app.parent).as_posix()
            entry = zipfile.ZipInfo.from_file(file, name)
            if file == executable:
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o755) << 16
            archive.writestr(entry, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as archive:
        binary = archive.getinfo("Payload/BlockyeesLocal.app/BlockyeesLocal")
        if not (binary.external_attr >> 16) & stat.S_IXUSR or archive.testzip():
            raise ValueError("Invalid IPA or lost executable permission")
    print("Unsigned iPad package for subsequent signing only:", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.app, args.output)
