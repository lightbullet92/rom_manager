async function driveAction(action, device) {
    try {
        const res = await fetch(`/api/drives/${action}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ device })
        });
        if (!res.ok) {
            const err = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (err.detail || res.statusText));
        }
        setTimeout(loadDrives, 1500);
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function ripDisc(device, defaultLabel) {
    const suggested = (defaultLabel || 'disc_image').replace(/[^\w\-]/g, '_') + '.iso';
    const filename = prompt(tr('prompt_rip_name', 'Введите имя файла для сохранения в data/files/:'), suggested);
    if (!filename) return;

    try {
        const res = await fetch('/api/burner/rip', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ device, filename })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function verifyDiscChecksum(device) {
    const expected = prompt(
        `${tr('prompt_checksum_expected', 'Введите эталонный SHA256 или MD5 для сверки (или оставьте пустым для расчёта):')} [${device}]`,
        ''
    );
    if (expected === null) return;

    try {
        const res = await fetch('/api/burner/checksum', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                target_type: 'device',
                target: device,
                expected_hash: expected.trim() || null
            })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
