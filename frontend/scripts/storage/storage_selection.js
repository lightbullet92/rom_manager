window.selectedStoragePaths = new Set();

function clearStorageSelection() {
    window.selectedStoragePaths.clear();
    updateSelectionToolbar();
}

function updateSelectionToolbar() {
    const btn = document.getElementById('btn-pack-selected');
    const countSpan = document.getElementById('selected-items-count');
    if (!btn || !countSpan) return;

    const count = window.selectedStoragePaths.size;
    countSpan.textContent = String(count);
    btn.style.display = count > 0 ? 'inline-block' : 'none';
}

function toggleStorageItemSelect(path, checked) {
    if (checked) {
        window.selectedStoragePaths.add(path);
    } else {
        window.selectedStoragePaths.delete(path);
    }
    updateSelectionToolbar();
}

function toggleSelectAllStorage(masterCheckbox) {
    const checkboxes = document.querySelectorAll('.storage-item-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = masterCheckbox.checked;
        const itemPath = cb.getAttribute('data-path');
        if (itemPath) {
            if (masterCheckbox.checked) {
                window.selectedStoragePaths.add(itemPath);
            } else {
                window.selectedStoragePaths.delete(itemPath);
            }
        }
    });
    updateSelectionToolbar();
}

async function packSelectedToIso() {
    if (window.selectedStoragePaths.size === 0) return;

    const defaultIso = `selection_${new Date().toISOString().slice(0, 10)}.iso`;
    const isoName = prompt(tr('prompt_pack_iso_name', 'Имя создаваемого ISO-образа в data/files/:'), defaultIso);
    if (!isoName) return;

    try {
        const res = await fetch('/api/burner/create-iso/selection', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                items: Array.from(window.selectedStoragePaths),
                iso_name: isoName,
                volume_label: 'ROM_SELECTION'
            })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        clearStorageSelection();
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
