## ROM Manager User Manual

### 1. Login, Registration & Appearance
* Open the server web URL in your browser (e.g., `http://deb-rom/`).
* On initial deployment, open the **"Register (local)"** tab and create an account — the first registered user automatically receives **administrator** privileges.
* If domain authentication is enabled by an administrator, select **"Domain (Active Directory)"** and sign in with your corporate credentials.
* Use the header controls on the right to switch between **light and dark UI themes** (☀️ / 🌙) and interface language (**RU / EN**).

### 2. Optical Drive Control ("Drives" tab)
The main dashboard displays all physical optical drives attached to the server (`/dev/sr0`, `/dev/sr1`, etc.) and inserted media status:

* **Eject / Load Tray:** open or close the drive tray remotely.
* **Disc Contents:** browse the full folder and file tree of an inserted disc without mounting it.
* **Rip ISO:** copy disc contents into an ISO image inside your personal library (`data/files/<username>/`).
* **Burn ISO:** select an ISO image from your library, choose write speed, and burn it onto blank media.
* **Erase RW:** perform a fast or full erase on rewritable discs (`CD-RW`, `DVD-RW`, `DVD+RW`, `BD-RE`).

### 3. ISO Image Library ("ISO Images" tab)
* **Upload Existing ISO:** upload `.iso`, `.img`, `.bin`, `.cue`, or `.nrg` files from your computer into your personal server folder.
* **Build ISO from Files:** select one or multiple files from your computer and pack them into a new ISO image with a custom volume label.
* **Available Images List:** download stored ISO images to your computer or delete unneeded ones.

### 4. Network Shares & Explorer ("Storage" tab)
* **Connect Network Shares:** click **"+ Connect Share"**, enter a folder alias, protocol (`SMB` or `NFS`), network path (e.g., `//192.168.1.10/archive`), and credentials *(requires an active license with the `smb_nfs` feature)*.
* **Explorer Actions:**
    * Navigate across your local ISO library (`data/files/<username>/`) and mounted network shares (`data/mounts/<username>/`).
    * Upload files via Drag & Drop, create folders, rename, and delete items.
    * **To ISO:** pack any folder or multiple checked files/folders into a single ISO image.
    * **Archive / Extract:** create multi-volume archives (`7z`, `zip`) with an option to automatically pack each volume into a separate ISO image (e.g., `4400 MB` chunks for burning across multiple `DVD-R` discs).
    * **Merge Volumes:** check all parts of a multi-volume archive (`.001`, `.002`, `.003`, etc.) and click the **"Merge Volumes"** button to join them back into a single archive file with optional automatic extraction *(requires an active license with the `archive_merge` feature)*.
    * **Hash:** calculate `SHA256` and `MD5` checksums to verify file integrity.
    * **Burn:** send an ISO image directly to an optical drive from the explorer.

### 5. Task Queue ("Tasks" tab)
* All long-running operations (burning, ripping, ISO building, archiving, volume merging, checksum calculation) run in the background with real-time progress updates.
* Each physical drive is protected by an exclusive lock, preventing two users from writing to the same drive simultaneously.
* Any active task can be aborted using the **"Cancel"** button.

### 6. Administration & Network ("Settings" tab)
Available to users with the `admin` role:

* **Authentication & Active Directory:** enable/disable local self-registration, set session lifetime, configure domain controller settings (`LDAP URL`, `Base DN`, admin group), and test AD connectivity *(requires `ad_ldap`)*.
* **Local Users:** create, block, reset passwords, toggle roles (`admin` / `user`), and delete local accounts.
* **Audit Log:** inspect and clear the history of user actions with timestamps, targets, and client IP addresses.
* **System, Network & Maintenance:**
    * View real-time server uptime, CPU load average, RAM usage, and available storage space.
    * Configure the **`br0`** network bridge (**DHCP** or **Static IP**, subnet mask, gateway, DNS) with automatic backup to `/etc/network/interfaces.d/br0.bak` *(requires `network_br0`)*.
    * Clean temporary build cache (`data/tmp_iso_build/`), download a diagnostics `.zip` bundle with service logs, and control server power (restart service, reboot, shut down).

### 7. Licensing, Updates & Branding ("System & License" tab)
Available to users with the `admin` role:

* **License & Feature Activation:** view the server's unique `Hardware ID` and upload a signed license file (`.lic`) to unlock enterprise modules (`ad_ldap`, `network_br0`, `smb_nfs`, `branding`, `archive_merge`).
* **Software Update:** check for and install updates from the connected Git repository or perform offline updates using a `.tar.gz` release archive.
* **Branding & Appearance:** customize the application title in the header and browser tab, upload an organization logo, or reset branding to defaults *(requires `branding`)*.
