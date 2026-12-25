# ROM Manager

**ROM Manager** is a corporate web server and software/hardware appliance for centralized management of optical drives (`CD` / `DVD` / `Blu-ray`), an ISO image library, and network storage shares (`SMB/CIFS`, `NFS`) on Linux.

## Key Features

* **Optical Drive Management:** real-time monitoring of attached drives (`/dev/sr*`) via WebSockets, tray control (`eject` / `load`), and disc directory tree inspection without mounting (`isoinfo`).
* **Disc Ripping, Burning & Erasing:**
    * Rip ISO images from optical discs (`ddrescue` with bad-sector recovery and `dd` fallback).
    * Burn ISO images to write-once and rewritable media (`wodim` for CD, `growisofs` for DVD and BD).
    * Fast and full erase for rewritable media (`CD-RW`, `DVD-RW`, `DVD+RW`, `BD-RE`).
* **ISO Builder & Multi-Volume Archiving:**
    * Upload ready ISO images or build new ones with long Unicode filename and deep directory nesting support (`genisoimage` with `-iso-level 3 -joliet-long -D -allow-limited-size`).
    * Multi-volume archiving (`7z`, `zip`) with automatic packing of each volume into an individual ISO image sized for target media.
    * `SHA256` and `MD5` checksum calculation and verification for files and optical discs.
* **Network Explorer & Multi-User Isolation:**
    * Mount and auto-mount `SMB/CIFS` and `NFS` network shares.
    * Per-user isolated workspace (`data/files/<user>/` and `data/mounts/<user>/`).
* **Hybrid Authentication, Licensing & Administration:**
    * Local user database (`SQLite` + `bcrypt`) and **Active Directory / LDAP** integration with admin group mapping.
    * User action audit log, light/dark UI theme switcher, multi-language support (`RU` / `EN`), and custom per-page Markdown content blocks (`data/content/pages/`).
    * System resource monitoring dashboard (`Uptime`, `CPU`, `RAM`, `Disk`), `br0` network bridge configuration (`DHCP` / `Static IP`), `.zip` diagnostics bundle export, and server power control.
    * Cryptographic feature licensing (`Ed25519` + `Hardware ID` binding), online Git updates, offline `.tar.gz` release updates, and custom branding (logo and application title).

## System Dependencies & Networking (Debian / Ubuntu)

```bash
apt update
apt install -y python3 python3-venv nginx cifs-utils nfs-common bridge-utils \
  wodim growisofs dvd+rw-tools genisoimage gddrescue p7zip-full eject
```

To safely manage IP settings from the web admin panel, isolate the `br0` bridge configuration in `/etc/network/interfaces.d/br0` (with `source /etc/network/interfaces.d/*` enabled in `/etc/network/interfaces`):

```text
auto br0
iface br0 inet dhcp
    bridge_ports enp3s0
    bridge_stp off
    bridge_fd 0
    bridge_maxwait 0
```

## Installation & Initial Setup

1. Create the dedicated service user and grant optical drive access:

```bash
useradd -r -m -d /var/lib/rom_man -s /usr/sbin/nologin rom_man
usermod -aG cdrom rom_man
```

2. Create a Python virtual environment and install dependencies:

```bash
cd /ftpsd/PYTHON/rom_manager
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
```

3. Run the interactive setup wizard (generates config files, `systemd` unit, and `Nginx` proxy config):

```bash
.venv/bin/python init.py
```

4. Configure `sudoers` rules for mounting shares, managing `br0` network settings, reading service logs, and power control:

```bash
cat << 'EOF' > /etc/sudoers.d/rom_manager
rom_man ALL=(ALL) NOPASSWD: /usr/bin/mount, /usr/bin/umount, /bin/mount, /bin/umount, /usr/bin/systemctl restart rom_man.service, /usr/bin/systemctl reboot, /usr/bin/systemctl poweroff, /usr/bin/journalctl, /usr/sbin/ifdown, /usr/sbin/ifup, /sbin/ifdown, /sbin/ifup, /usr/bin/tee /etc/network/interfaces.d/br0, /usr/bin/cp /etc/network/interfaces.d/br0 /etc/network/interfaces.d/br0.bak
EOF
chmod 0440 /etc/sudoers.d/rom_manager
```

5. Build frontend bundles, set permissions, and start the service:

```bash
./fix_perms.sh -r
```

## Maintenance, Testing & Appliance Packaging

* **Build frontend bundles, regenerate `ARCHITECTURE.en.md` & update permissions:**

```bash
./fix_perms.sh      # without service restart
./fix_perms.sh -r   # with rom_man.service restart
```

* **System health diagnostics (dependencies, permissions, CLI tools, DB, HTTP):**

```bash
.venv/bin/python healthcheck.py
```

* **End-to-end API & background worker smoke test:**

```bash
.venv/bin/python smoke_test.py
```

* **License issuance & appliance packaging (`licensing/`):**

```bash
.venv/bin/python licensing/generate_keys.py           # generate Ed25519 keypair (once)
.venv/bin/python licensing/issue_license.py --help    # issue signed customer license (.lic)
./licensing/export_appliance.sh                       # build clean commercial package without private keys
./licensing/export_appliance.sh --open                # build unrestricted open package
```

For the full project file tree and module descriptions, see [ARCHITECTURE.en.md](ARCHITECTURE.en.md).
