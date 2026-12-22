async function openStorageBurnModal(relPath, fileName) {
    const driveSelect = document.getElementById('storage-burn-drive-select');
    driveSelect.innerHTML = `<option value="">${tr('drives_searching', 'Поиск приводов...')}</option>`;
    document.getElementById('storage-burn-path').value = relPath;
    document.getElementById('storage-burn-filename').textContent = fileName;
    document.getElementById('storage-burn-modal').style.display = 'flex';

    try {
        const res = await fetch('/api/drives');
        const data = await res.json();
        const freeDrives = (data.drives || []).filter(d => !d.is_busy);

        if (freeDrives.length === 0) {
            driveSelect.innerHTML = `<option value="">${tr('modal_storage_burn_no_drives', 'Нет доступных или свободных приводов')}</option>`;
            return;
        }
        driveSelect.innerHTML = freeDrives.map(d =>
            `<option value="${d.path}">${d.vendor} ${d.model} (${d.path})</option>`
        ).join('');
    } catch (e) {
        driveSelect.innerHTML = `<option value="">${tr('err_prefix', 'Ошибка')}</option>`;
    }
}

function closeStorageBurnModal() {
    document.getElementById('storage-burn-modal').style.display = 'none';
}

async function submitStorageBurn() {
    const device = document.getElementById('storage-burn-drive-select').value;
    const relPath = document.getElementById('storage-burn-path').value;
    const speedVal = document.getElementById('storage-burn-speed-select').value;
    const ejectAfter = document.getElementById('storage-burn-eject-check').checked;

    if (!device) {
        alert(tr('alert_select_drive', 'Выберите привод для записи'));
        return;
    }

    try {
        const res = await fetch('/api/burner/burn', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                device,
                filename: relPath,
                speed: speedVal ? parseInt(speedVal, 10) : null,
                eject_after: ejectAfter
            })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        closeStorageBurnModal();
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
