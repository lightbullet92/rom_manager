window.storageCurrentPath = 'mounts';
let storageParentPath = null;

async function browsePath(path) {
    const container = document.getElementById('browser-container');
    clearStorageSelection();

    try {
        const res = await fetch(`/api/storage/browse?path=${encodeURIComponent(path)}`);
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }

        window.storageCurrentPath = data.current_path;
        storageParentPath = data.parent_path;
        document.getElementById('current-path-label').textContent = `data/${window.storageCurrentPath}`;
        document.getElementById('btn-dir-up').disabled = !storageParentPath;

        container.innerHTML = renderStorageTable(data.entries || [], window.storageCurrentPath);
    } catch (e) {
        container.innerHTML = `<p class="storage-error-msg">${tr('err_prefix', 'Ошибка')}: ${e.message}</p>`;
    }
}

function goUpDirectory() {
    if (storageParentPath) browsePath(storageParentPath);
}
