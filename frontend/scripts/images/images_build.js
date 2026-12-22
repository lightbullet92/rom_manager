async function buildIsoFromFiles() {
    const nameInput = document.getElementById('build-iso-name');
    const labelInput = document.getElementById('build-iso-label');
    const filesInput = document.getElementById('build-iso-files');
    const btn = document.getElementById('build-iso-btn');

    const isoName = nameInput.value.trim();
    if (!isoName) {
        alert(tr('alert_enter_iso_name', 'Укажите имя создаваемого ISO-файла'));
        return;
    }
    if (!filesInput.files || filesInput.files.length === 0) {
        alert(tr('alert_select_build_files', 'Выберите хотя бы один файл для упаковки в образ'));
        return;
    }

    const formData = new FormData();
    formData.append('iso_name', isoName);
    formData.append('volume_label', labelInput.value.trim() || 'ROM_ARCHIVE');

    for (const file of filesInput.files) {
        formData.append('files', file, file.webkitRelativePath || file.name);
    }

    btn.disabled = true;
    btn.textContent = tr('build_sending', 'Отправка файлов...');

    try {
        const res = await fetch('/api/burner/create-iso/upload', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    } finally {
        btn.disabled = false;
        btn.textContent = tr('images_build_btn', 'Собрать ISO');
    }
}
