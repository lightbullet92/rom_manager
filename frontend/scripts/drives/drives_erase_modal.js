function openEraseModal(device) {
    document.getElementById('erase-device-input').value = device;
    document.getElementById('erase-device-label').textContent = device;
    document.getElementById('erase-modal').style.display = 'flex';
}

function closeEraseModal() {
    document.getElementById('erase-modal').style.display = 'none';
}

async function submitErase() {
    const device = document.getElementById('erase-device-input').value;
    const mode = document.getElementById('erase-mode-select').value;
    const ejectAfter = document.getElementById('erase-eject-check').checked;

    if (!confirm(`${tr('confirm_erase', 'Все данные на перезаписываемом диске будут стерты. Продолжить?')} (${device})`)) {
        return;
    }

    try {
        const res = await fetch('/api/burner/erase', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ device, mode, eject_after: ejectAfter })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        closeEraseModal();
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
