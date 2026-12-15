---
title: Laptop Disk Encryption
---

## Overview

All laptops are required to have full disk encryption enabled.

All team members needed to provide proof of disk encryption in the new laptop order or onboarding issue.

## Apple macOS

> **No Action Required:** We use [Fleet](/handbook/security/corporate/systems/macos/) to enable FileVault for you automatically and monitor for any laptops that are misconfigured. New Macs turn on FileVault during setup. Manually enrolled Macs prompt you to log out and back in to turn it on.

### Verify and provide proof of encryption

1. Choose **Apple menu** > **System Settings**.
2. Click **Privacy & Security**.
3. Scroll down to **FileVault** and verify that it is turned on.
4. Choose **Apple menu** > **About This Mac** to show your serial number.
5. If you need to provide proof of encryption, take a single screenshot with both windows side by side.

[Vendor Docs - Protect data on your Mac with FileVault](https://support.apple.com/guide/mac-help/protect-data-on-your-mac-with-filevault-mh11785/mac)

## Linux

You need to enable Disk Encryption when you first set up the OS. Enabling the feature later is not recommended as it can lead to instability.

To provide proof of encryption, take a screenshot showing the output of `sudo dmsetup ls && sudo dmidecode -s system-serial-number && cat /etc/fstab`.
