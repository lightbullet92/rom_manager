async function createNewFolder() {
    const folderName = prompt(tr('prompt_folder_name', 'Введите имя новой папки:'));
    if (!folderName || !folderName.trim()) return;

    const cleanName = folderName.trim().replace(/[\\/]/g, '_');
    const newPath = `${window.storageCurrentPath}/${cleanName}`;

    try {
        const res = await fetch('/api/storage/mkdir', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: newPath })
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

async function renameStorageItem(path, currentName) {
    const newName = prompt(tr('prompt_rename_item', 'Введите новое имя:'), currentName);
    if (!newName || !newName.trim() || newName.trim() === currentName) return;

    try {
        const res = await fetch('/api/storage/rename', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path, new_name: newName.trim() })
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
