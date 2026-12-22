let pendingDeletePath = null;

function deleteStorageItem(path, name) {
    const modal = document.getElementById('delete-confirm-modal');
    if (!modal) {
        if (!confirm(`${tr('confirm_delete_item', 'Удалить безвозвратно')} "${name}"?`)) return;
        executeStorageDelete(path);
        return;
    }

    pendingDeletePath = path;
    document.getElementById('delete-target-name').textContent = name;
    document.getElementById('delete-target-path').textContent = `data/${path}`;
    modal.style.display = 'flex';
}

function closeDeleteConfirmModal() {
    pendingDeletePath = null;
    const modal = document.getElementById('delete-confirm-modal');
    if (modal) modal.style.display = 'none';
}

async function submitStorageDelete() {
    if (!pendingDeletePath) return;
    const targetPath = pendingDeletePath;
    const btn = document.getElementById('btn-confirm-delete-submit');
    if (btn) btn.disabled = true;

    try {
        await executeStorageDelete(targetPath);
        closeDeleteConfirmModal();
    } finally {
        if (btn) btn.disabled = false;
    }
}

async function executeStorageDelete(path) {
    try {
        const res = await fetch(`/api/storage/item?path=${encodeURIComponent(path)}`, {
            method: 'DELETE'
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        browsePath(window.storageCurrentPath);
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
