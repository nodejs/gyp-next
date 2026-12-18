#!/usr/bin/env python3

"""Unit tests for the xcode_emulation.py file."""

import sys
import unittest
from unittest import mock

from gyp.common import GypError
from gyp.xcode_emulation import XcodeSettings


class TestXcodeSettings(unittest.TestCase):
    def setUp(self):
        if sys.platform != "darwin":
            self.skipTest("This test only runs on macOS")

    def test_GetCflags(self):
        target = {
            "type": "static_library",
            "configurations": {
                "Release": {},
            },
        }
        configuration_name = "Release"
        xcode_settings = XcodeSettings(target)
        cflags = xcode_settings.GetCflags(configuration_name, "arm64")

        # Do not quote `-arch arm64` with spaces in one string.
        self.assertEqual(
            cflags,
            ["-fasm-blocks", "-mpascal-strings", "-Os", "-gdwarf-2", "-arch", "arm64"],
        )

    def GypToBuildPath(self, path):
        return path

    def test_GetLdflags(self):
        target = {
            "type": "static_library",
            "configurations": {
                "Release": {},
            },
        }
        configuration_name = "Release"
        xcode_settings = XcodeSettings(target)
        ldflags = xcode_settings.GetLdflags(
            configuration_name, "PRODUCT_DIR", self.GypToBuildPath, "arm64"
        )

        # Do not quote `-arch arm64` with spaces in one string.
        self.assertEqual(ldflags, ["-arch", "arm64", "-LPRODUCT_DIR"])

    def test_SdkPathWithoutSdkrootNamesMacosx(self):
        target = {"type": "static_library", "configurations": {"Release": {}}}
        xcode_settings = XcodeSettings(target)
        calls = []

        def fake_stdout(cmdlist):
            calls.append(cmdlist)
            return "/SDKs/MacOSX.sdk"

        with (
            mock.patch.dict(XcodeSettings._sdk_path_cache, clear=True),
            mock.patch("gyp.xcode_emulation.GetStdoutQuiet", side_effect=fake_stdout),
        ):
            self.assertEqual(xcode_settings._SdkPath("Release"), "/SDKs/MacOSX.sdk")

        # Never `--sdk ""`: it can pick the Command Line Tools SDK over Xcode's.
        self.assertEqual(calls, [["xcrun", "--sdk", "macosx", "--show-sdk-path"]])

    def test_SdkPathWithoutDeveloperToolsIsNone(self):
        target = {"type": "static_library", "configurations": {"Release": {}}}
        xcode_settings = XcodeSettings(target)

        # Without Xcode or the Command Line Tools, the /usr/bin/xcrun stub
        # exits non-zero; with no xcrun at all, Popen raises OSError.
        for error in (GypError("Error 1 running xcrun"), OSError("no xcrun")):
            with (
                self.subTest(error=type(error).__name__),
                mock.patch.dict(XcodeSettings._sdk_path_cache, clear=True),
                mock.patch("gyp.xcode_emulation.GetStdoutQuiet", side_effect=error),
            ):
                self.assertIsNone(xcode_settings._SdkPath("Release"))


if __name__ == "__main__":
    unittest.main()
