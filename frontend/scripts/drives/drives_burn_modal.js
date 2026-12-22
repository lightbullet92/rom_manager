async function openBurnModal(device) {
    const select = document.getElementById('burn-file-select');
    select.innerHTML = `<option value="">${tr('modal_burn_loading', 'Загрузка списка образов...')}</option>`;
    document.getElementById('burn-device-input').value = device;
    document.getElementById('burn-device-label').textContent = device;
    document.getElementById('burn-modal').style.display = 'flex';

    try {
        const res = await fetch('/api/files');
        const data = await res.json();
        if (!data.files || data.files.length === 0) {
            select.innerHTML = `<option value="">${tr('modal_burn_no_files', 'Нет доступных образов в data/files/')}</option>`;
            return;
        }
        select.innerHTML = data.files.map(f =>
            `<option value="${f.name}">${f.display_name || f.name} (${formatBytes(f.size_bytes)})</option>`
        ).join('');
    } catch (e) {
        select.innerHTML = `<option value="">${tr('err_prefix', 'Ошибка')}</option>`;
    }
}

function closeBurnModal() {
    document.getElementById('burn-modal').style.display = 'none';
}

async function submitBurn() {
    const device = document.getElementById('burn-device-input').value;
    const filename = document.getElementById('burn-file-select').value;
    const speedVal = document.getElementById('burn-speed-select').value;
    const ejectAfter = document.getElementById('burn-eject-check').checked;

    if (!filename) {
        alert(tr('alert_select_iso', 'Выберите ISO-образ для записи'));
        return;
    }

    try {
        const res = await fetch('/api/burner/burn', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                device,
                filename,
                speed: speedVal ? parseInt(speedVal, 10) : null,
                eject_after: ejectAfter
            })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        closeBurnModal();
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
