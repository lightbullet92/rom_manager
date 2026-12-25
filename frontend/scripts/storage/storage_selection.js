const selectedStorageSet = new Set();

function getSelectedStoragePaths() {
    return Array.from(selectedStorageSet);
}

function updateStorageSelectionUI() {
    const selected = getSelectedStoragePaths();
    const bar = document.getElementById('selection-bar')
        || document.getElementById('storage-selection-bar')
        || document.getElementById('selection-toolbar');
    const countEl = document.getElementById('selected-count')
        || document.getElementById('selection-count');

    if (countEl) {
        countEl.textContent = selected.length;
    }

    if (bar) {
        bar.style.display = selected.length > 0 ? 'flex' : 'none';
    }

    if (typeof updateMergeButtonVisibility === 'function') {
        updateMergeButtonVisibility(selected);
    }
}

function toggleStorageItemSelect(path, isChecked) {
    if (isChecked) {
        selectedStorageSet.add(path);
    } else {
        selectedStorageSet.delete(path);
    }
    updateStorageSelectionUI();
}

function toggleSelectAllStorage(masterCheckbox) {
    const boxes = document.querySelectorAll('.storage-item-checkbox');
    boxes.forEach(cb => {
        cb.checked = masterCheckbox.checked;
        const p = cb.getAttribute('data-path') || cb.value;
        if (p) {
            if (masterCheckbox.checked) {
                selectedStorageSet.add(p);
            } else {
                selectedStorageSet.delete(p);
            }
        }
    });
    updateStorageSelectionUI();
}

function clearStorageSelection() {
    selectedStorageSet.clear();
    document.querySelectorAll('.storage-item-checkbox').forEach(cb => {
        cb.checked = false;
    });
    updateStorageSelectionUI();
}

async function buildIsoFromSelection() {
    const selected = getSelectedStoragePaths();
    if (selected.length === 0) {
        alert(tr('alert_select_items', 'Выберите хотя бы один файл или папку'));
        return;
    }

    const isoName = prompt(
        tr('prompt_iso_name', 'Введите имя создаваемого ISO-образа:'),
        'selection_archive.iso'
    );
    if (!isoName || !isoName.trim()) return;

    const volumeLabel = prompt(
        tr('prompt_volume_label', 'Введите метку тома (Volume Label):'),
        'ROM_SELECTION'
    ) || 'ROM_SELECTION';

    try {
        const res = await fetch('/api/burner/create-iso/selection', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                paths: selected,
                iso_name: isoName.trim(),
                volume_label: volumeLabel.trim()
            })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.href = '/tasks';
    } catch (err) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + err.message);
    }
}
