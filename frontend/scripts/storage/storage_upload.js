function triggerStorageUpload() {
    const input = document.getElementById('storage-upload-input');
    if (!input) return;
    input.value = '';
    input.click();
}

function handleStorageFilesSelected(input) {
    if (!input.files || input.files.length === 0) return;
    uploadStorageFileList(input.files);
}

function uploadStorageFileList(fileList) {
    if (!fileList || fileList.length === 0) return;

    const formData = new FormData();
    formData.append('path', window.storageCurrentPath || 'mounts');
    for (const file of fileList) {
        formData.append('files', file, file.name);
    }

    const btn = document.getElementById('btn-storage-upload');
    const wrap = document.getElementById('storage-upload-progress-wrap');
    const bar = document.getElementById('storage-upload-progress-bar');
    const statusText = document.getElementById('storage-upload-status-text');

    if (btn) btn.disabled = true;
    wrap.style.display = 'block';
    bar.style.width = '0%';
    statusText.textContent = tr('upload_preparing', 'Подготовка к загрузке...');

    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/storage/upload', true);

    xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) {
            const percent = Math.round((e.loaded / e.total) * 100);
            bar.style.width = percent + '%';
            statusText.textContent = `${tr('upload_progress', 'Загрузка')}: ${percent}% (${formatBytes(e.loaded)} ${tr('upload_of', 'из')} ${formatBytes(e.total)})`;
        }
    };

    xhr.onload = () => {
        if (btn) btn.disabled = false;
        if (xhr.status >= 200 && xhr.status < 300) {
            statusText.textContent = tr('upload_done', 'Файлы успешно загружены!');
            browsePath(window.storageCurrentPath);
            setTimeout(() => { wrap.style.display = 'none'; }, 2500);
        } else {
            let errMsg = xhr.statusText;
            try {
                const resp = JSON.parse(xhr.responseText);
                errMsg = resp.detail || errMsg;
            } catch (_) {}
            statusText.textContent = `${tr('err_prefix', 'Ошибка')}: ` + errMsg;
        }
    };

    xhr.onerror = () => {
        if (btn) btn.disabled = false;
        statusText.textContent = tr('upload_net_error', 'Сетевая ошибка при отправке файлов');
    };

    xhr.send(formData);
}

function initStorageDragAndDrop() {
    const dropzone = document.getElementById('storage-browser-card');
    if (!dropzone) return;

    let dragCounter = 0;

    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropzone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
        });
    });

    dropzone.addEventListener('dragenter', () => {
        dragCounter++;
        dropzone.classList.add('drag-over');
    });

    dropzone.addEventListener('dragleave', () => {
        dragCounter--;
        if (dragCounter <= 0) {
            dragCounter = 0;
            dropzone.classList.remove('drag-over');
        }
    });

    dropzone.addEventListener('drop', (e) => {
        dragCounter = 0;
        dropzone.classList.remove('drag-over');
        const files = e.dataTransfer?.files;
        if (files && files.length > 0) {
            uploadStorageFileList(files);
        }
    });
}

document.addEventListener('DOMContentLoaded', initStorageDragAndDrop);
