"""Check the device build in CI or a privately exported Release Testing IPA on macOS."""
import argparse
import datetime
import getpass
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def check_app(info, entitlements, bundle, container):
    require(info.get("CFBundleIdentifier") == bundle, "Unexpected bundle ID")
    require(info.get("CFBundleSupportedPlatforms") == ["iPhoneOS"]
            and info.get("UIDeviceFamily") == [2], "Expected an iPad device build")
    require(container in info.get("NSUbiquitousContainers", {}), "Missing Info.plist container")
    for key in ("icloud-container-identifiers", "ubiquity-container-identifiers"):
        require(entitlements.get("com.apple.developer." + key) == [container],
                "Unexpected " + key)
    require("CloudDocuments" in entitlements.get("com.apple.developer.icloud-services", []),
            "Missing CloudDocuments")


def check_profile(profile, signed, bundle, udid):
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    require(profile["ExpirationDate"] > now, "Profile expired")
    require(udid and udid in profile.get("ProvisionedDevices", []), "iPad absent from profile")
    allowed = profile["Entitlements"]
    team = signed.get("com.apple.developer.team-identifier")
    require(team and team in profile["TeamIdentifier"], "Team mismatch")
    identifier = signed.get("application-identifier")
    require(identifier == allowed.get("application-identifier")
            and identifier in [p + "." + bundle for p in profile["ApplicationIdentifierPrefix"]],
            "Explicit App ID mismatch")
    require(not allowed.get("get-task-allow") and not signed.get("get-task-allow"),
            "Expected distribution signing, found debugging")


def read_plist(*command):
    return plistlib.loads(subprocess.check_output(command))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--unsigned-app", type=Path)
    mode.add_argument("--ipa", type=Path)
    parser.add_argument("--bundle", default="app.blockyees.notebooks")
    parser.add_argument("--container", default="iCloud.app.blockyees.notebooks")
    args = parser.parse_args()
    if args.unsigned_app:
        info = plistlib.loads((args.unsigned_app / "Info.plist").read_bytes())
        declared = plistlib.loads(Path("config/Blockyees.entitlements").read_bytes())
        check_app(info, declared, args.bundle, args.container)
        print("Unsigned device build only. Not installable.")
        return

    require(sys.stdin.isatty(), "Run locally in a terminal")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ditto", "-x", "-k", args.ipa.resolve(), tmp], check=True)
        app = Path(tmp) / "Payload/Blockyees.app"
        subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
        signed = read_plist("codesign", "-d", "--entitlements", "-", app)
        info = plistlib.loads((app / "Info.plist").read_bytes())
        check_app(info, signed, args.bundle, args.container)
        profile = read_plist("security", "cms", "-D", "-i", app / "embedded.mobileprovision")
        check_profile(profile, signed, args.bundle, getpass.getpass("Local iPad UDID: ").strip())
        print("Local checks passed. Minimum iPadOS:", info["MinimumOSVersion"])
        print("Device installation and iCloud access still require testing.")


if __name__ == "__main__":
    main()
