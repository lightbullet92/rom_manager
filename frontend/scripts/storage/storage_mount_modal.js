function openMountModal() {
    document.getElementById('mount-modal').style.display = 'flex';
}

function closeMountModal() {
    document.getElementById('mount-modal').style.display = 'none';
}

async function submitMount() {
    try {
        const modal = document.getElementById('mount-modal');
        const inputs = modal ? Array.from(modal.querySelectorAll('input:not([type="checkbox"]), select')) : [];
        const getByIds = (...ids) => {
            for (const id of ids) {
                const el = document.getElementById(id);
                if (el && typeof el.value === 'string') return el.value.trim();
            }
            return '';
        };

        const payload = {
            name: getByIds('mnt-name', 'mount-name') || (inputs[0]?.value || '').trim(),
            protocol: getByIds('mnt-proto', 'mount-proto', 'mnt-protocol', 'mount-protocol') || (inputs[1]?.value || 'smb').trim(),
            source: getByIds('mnt-source', 'mount-source', 'mnt-path', 'mount-path') || (inputs[2]?.value || '').trim(),
            username: getByIds('mnt-user', 'mount-user', 'mnt-username', 'mount-username') || (inputs[3]?.value || '').trim(),
            password: document.getElementById('mnt-pass')?.value ?? document.getElementById('mount-pass')?.value ?? document.getElementById('mount-password')?.value ?? (inputs[4]?.value || ''),
            domain: getByIds('mnt-domain', 'mount-domain') || (inputs[5]?.value || '').trim(),
            options: getByIds('mnt-opts', 'mount-opts', 'mnt-options', 'mount-options') || (inputs[6]?.value || '').trim(),
            auto_mount: Boolean((document.getElementById('mnt-auto') || document.getElementById('mount-auto') || modal?.querySelector('input[type="checkbox"]'))?.checked)
        };

        if (!payload.name || !payload.source) {
            alert(tr('err_prefix', 'Ошибка') + ': Заполните имя папки и сетевой путь');
            return;
        }

        const res = await fetch('/api/storage/mounts', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const raw = await res.text();
        let data = {};
        try {
            data = JSON.parse(raw);
        } catch (_) {
            data = { detail: raw };
        }

        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        closeMountModal();
        await loadMounts();
        browsePath('mounts');
    } catch (e) {
        alert(`${tr('err_net', 'Ошибка')}: ` + e.message);
    }
}
