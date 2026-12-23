function uploadExistingIso() {
    const input = document.getElementById('upload-iso-input');
    const file = input.files[0];
    if (!file) {
        alert(tr('alert_choose_iso', 'Выберите файл образа с компьютера'));
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    const wrap = document.getElementById('upload-progress-wrap');
    const bar = document.getElementById('upload-progress-bar');
    const statusText = document.getElementById('upload-status-text');
    const btn = document.getElementById('btn-upload-iso');

    wrap.style.display = 'block';
    bar.style.width = '0%';
    btn.disabled = true;

    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/files/upload', true);

    xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) {
            const pct = Math.round((e.loaded / e.total) * 100);
            bar.style.width = pct + '%';
            statusText.textContent = `${tr('images_uploading', 'Загрузка')}: ${pct}% (${formatBytes(e.loaded)} / ${formatBytes(e.total)})`;
        }
    };

    xhr.onload = () => {
        btn.disabled = false;
        if (xhr.status >= 200 && xhr.status < 300) {
            statusText.textContent = tr('images_upload_done', 'Файл успешно загружен!');
            input.value = '';
            const labelSpan = document.getElementById('upload-iso-name');
            if (labelSpan) labelSpan.textContent = tr('file_not_chosen', 'Файл не выбран');
            loadImages();
            setTimeout(() => { wrap.style.display = 'none'; }, 2500);
        } else {
            let detail = xhr.statusText;
            try {
                detail = JSON.parse(xhr.responseText).detail || detail;
            } catch (_) {}
            alert(`${tr('err_prefix', 'Ошибка')}: ` + detail);
            wrap.style.display = 'none';
        }
    };

    xhr.onerror = () => {
        btn.disabled = false;
        alert(tr('err_net', 'Сетевая ошибка при загрузке файла'));
        wrap.style.display = 'none';
    };

    xhr.send(formData);
}

async function buildIsoFromFiles() {
    const filesInput = document.getElementById('build-files-input');
    const isoName = document.getElementById('build-iso-name').value.trim();
    const volumeLabel = document.getElementById('build-volume-label').value.trim() || 'ROM_ARCHIVE';

    if (!filesInput.files || filesInput.files.length === 0) {
        alert(tr('alert_choose_files', 'Выберите один или несколько файлов для упаковки'));
        return;
    }
    if (!isoName) {
        alert(tr('alert_enter_iso_name', 'Введите имя будущего ISO-файла'));
        return;
    }

    const formData = new FormData();
    formData.append('iso_name', isoName);
    formData.append('volume_label', volumeLabel);
    for (const f of filesInput.files) {
        formData.append('files', f);
    }

    const btn = document.getElementById('btn-build-iso');
    btn.disabled = true;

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
    }
}
