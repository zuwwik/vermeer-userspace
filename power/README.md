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
