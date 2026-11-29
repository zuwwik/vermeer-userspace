# Desktop power controls

`vermeer-controls.py` provides separate one-shot torch and automatic-rotation
toggles. Install it as `/usr/local/bin/vermeer-controls`, the two `.desktop`
files in `/usr/local/share/applications/`, and `71-vermeer-torch.rules` in
`/etc/udev/rules.d/`. Add the launchers to the KDE panel or desktop separately.
They run only when clicked, without a background polling service.

The torch uses 40% of the board's 500 mA limit (200 mA). A second invocation
turns it off. Flash-strobe and hardware limits are unchanged. Rotation uses
KScreen's native per-display automatic-rotation policy.

# ADSP failure capture

Install `vermeer-adsp-dump.py` as `/usr/local/libexec/vermeer-adsp-dump`,
`vermeer-adsp-dump@.service` in `/etc/systemd/system/`, and
`75-vermeer-adsp-dump.rules` in `/etc/udev/rules.d/`. Reload systemd and udev.
The service runs only when the kernel publishes an ADSP devcoredump. It saves
at most two completed dumps, up to 128 MiB each, plus the nearby kernel log in
the root-only `/var/lib/vermeer-diagnostics/adsp/` directory. These files may
contain private information and must stay off public repositories.

The helper does not restart or reconfigure the DSP. It records failures for
diagnosis; it does not fix the initial charger-firmware exceptions. Experimental
USB power policies and temporary kernel observers are not part of this setup.

# ALSA device removal

Install `vermeer-audio-hotplug.py` as
`/usr/local/libexec/vermeer-audio-hotplug`, and the matching `.service` and
`.path` files under `~/.config/systemd/user/`. Enable
`vermeer-audio-hotplug.path` with `systemctl --user enable --now`.

The path unit reacts to changes in `/dev/snd`; there is no background polling.
The helper checks the session's actual WirePlumber and PipeWire service PIDs,
then restarts only a service still holding a deleted ALSA control or PCM
device. It does not open a microphone, change mixer settings, or restart ADSP.

This handles an observed recovery stall: `snd_card_disconnect_sync()` waits
for two deleted `controlC0` descriptors retained by WirePlumber, so ADSP's
GLINK removal cannot finish. Releasing those descriptors allowed recovery
to finish without a phone reboot. This is separate from the initial closed
DSP firmware exception, whose source remains unproven.

## Suspend during SSH access

The Nura SSH PAM profile explicitly included `pam_systemd.so inhibit=sleep`.
Every SSH session then held a blocking sleep inhibitor, preventing the desktop
Sleep action while remote diagnostics were connected. The kernel can support
deep suspend even when the desktop request is blocked this way.

`../rootfs/sshd-suspend.patch` removes only this option and keeps the PAM module
and authentication/session stack. Back up `/etc/pam.d/sshd`, review the patch,
and apply it only if that exact Nura-specific line is present. Ordinary Gentoo
PAM profiles do not need to be replaced. The change affects new SSH sessions;
existing sessions release their inhibitor when they disconnect. No sshd restart
is needed.

Check with `systemd-inhibit --list` and `loginctl`/logind's `CanSuspend` method.
RTC-assisted suspend/resume is a separate kernel test; setting an alarm does
not prove that the desktop action reached the suspend service.
