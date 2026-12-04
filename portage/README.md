# Gentoo support packages

This small overlay vendors the GURU ebuilds and source digests for feedbackd
0.8.9, gmobile 0.6.0 and feedbackd-device-themes 0.8.8. Original ebuilds:
https://gitweb.gentoo.org/repo/proj/guru.git/tree/dev-libs/

They retain the Gentoo Authors copyright and GPL-2 license. feedbackd's LICENSE
field describes both its GPL-3+ daemon and LGPL-2.1+ library. The feedbackd ebuild
also updates the GLib schema cache on install/removal; otherwise D-Bus activation
aborts before the keyboard can request a vibration.

Waydroid 1.6.3, Python gbinder 1.3.1, gbinder 1.1.52 and libglibutil 1.0.82
are vendored from GURU commit `f98dc5bebacebaa70d11722881ae83e628d4dd36`:
https://github.com/gentoo/guru/tree/f98dc5bebacebaa70d11722881ae83e628d4dd36
Their source Manifests and required environment patches are retained.
The local Waydroid r1 revision replaces its non-executable `/dev/null` LXC
post-stop hook with `/usr/bin/true`, so a normal stop does not return status 126.

Only these packages are exposed through `vermeer-gentoo`; enabling the complete
GURU repository is unnecessary. Sources are fetched from Phosh releases and
checked against the retained Manifests. The phone's existing uaccess haptics
rule grants the active desktop session access without broad input permissions.
