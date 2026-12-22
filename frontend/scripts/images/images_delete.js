let pendingIsoDeleteName = null;

function deleteIsoImage(filename) {
    const modal = document.getElementById('delete-confirm-modal');
    if (!modal) {
        if (!confirm(`${tr('confirm_delete_iso', 'Удалить образ')} "${filename}"?`)) return;
        executeIsoDelete(filename);
        return;
    }

    pendingIsoDeleteName = filename;
    document.getElementById('delete-target-name').textContent = filename;
    document.getElementById('delete-target-path').textContent = `data/files/${filename}`;
    modal.style.display = 'flex';
}

function closeDeleteConfirmModal() {
    pendingIsoDeleteName = null;
    const modal = document.getElementById('delete-confirm-modal');
    if (modal) modal.style.display = 'none';
}

async function submitStorageDelete() {
    if (!pendingIsoDeleteName) return;
    const targetName = pendingIsoDeleteName;
    const btn = document.getElementById('btn-confirm-delete-submit');
    if (btn) btn.disabled = true;

    try {
        await executeIsoDelete(targetName);
        closeDeleteConfirmModal();
    } finally {
        if (btn) btn.disabled = false;
    }
}

async function executeIsoDelete(filename) {
    try {
        const res = await fetch(`/api/files/${encodeURIComponent(filename)}`, { method: 'DELETE' });
        if (!res.ok) {
            const data = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        loadImages();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
