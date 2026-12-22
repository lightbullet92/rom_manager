async function copyIsoToFiles(sourcePath) {
    try {
        const res = await fetch('/api/storage/copy-to-files', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ source_path: sourcePath })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(`${tr('msg_iso_copied', 'Образ скопирован в data/files/ и доступен для записи на вкладке «Приводы».')} (${data.name})`);
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function packFolderToIso(sourcePath, folderName) {
    const defaultIso = `${folderName}.iso`;
    const isoName = prompt(tr('prompt_pack_iso_name', 'Имя создаваемого ISO-образа в data/files/:'), defaultIso);
    if (!isoName) return;

    try {
        const res = await fetch('/api/burner/create-iso/folder', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                source_dir: sourcePath,
                iso_name: isoName,
                volume_label: folderName.substring(0, 30)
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

async function calculateFileChecksum(sourcePath, fileName) {
    const expectedHash = prompt(
        `${tr('prompt_checksum_expected', 'Введите эталонный SHA256 или MD5 для сверки (или оставьте пустым для расчёта):')} (${fileName})`,
        ''
    );
    if (expectedHash === null) return;

    try {
        const res = await fetch('/api/burner/checksum', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                target_type: 'file',
                target: sourcePath,
                expected_hash: expectedHash.trim() || null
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
