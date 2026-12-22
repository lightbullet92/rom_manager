function openArchiveModal(sourcePath, itemName) {
    document.getElementById('arch-source-path').value = sourcePath;
    document.getElementById('arch-source-label').textContent = itemName;
    document.getElementById('arch-name-input').value = `${itemName}.7z`;
    document.getElementById('archive-modal').style.display = 'flex';
    toggleCustomSplitSize();
}

function closeArchiveModal() {
    document.getElementById('archive-modal').style.display = 'none';
}

function toggleCustomSplitSize() {
    const preset = document.getElementById('arch-split-preset').value;
    const customGroup = document.getElementById('arch-custom-size-group');
    if (customGroup) {
        customGroup.style.display = preset === 'custom' ? 'block' : 'none';
    }
}

async function submitArchive() {
    const sourcePath = document.getElementById('arch-source-path').value;
    const archiveName = document.getElementById('arch-name-input').value.trim();
    const archiveFormat = document.getElementById('arch-format-select').value;
    const compressionLevel = parseInt(document.getElementById('arch-level-select').value, 10);
    const preset = document.getElementById('arch-split-preset').value;
    const packIso = document.getElementById('arch-pack-iso-check').checked;

    if (!archiveName) {
        alert(tr('alert_enter_arch_name', 'Укажите имя архива'));
        return;
    }

    let splitSizeMb = null;
    if (preset === 'custom') {
        splitSizeMb = parseInt(document.getElementById('arch-custom-mb-input').value, 10) || null;
    } else if (preset !== '') {
        splitSizeMb = parseInt(preset, 10);
    }

    try {
        const res = await fetch('/api/burner/archive', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                source_path: sourcePath,
                archive_name: archiveName,
                archive_format: archiveFormat,
                compression_level: compressionLevel,
                split_size_mb: splitSizeMb,
                pack_volumes_to_iso: packIso
            })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        closeArchiveModal();
        window.location.href = '/tasks';
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function extractArchiveItem(sourcePath, fileName) {
    const baseName = fileName.replace(/\.(7z|zip|rar|tar|gz|tgz|bz2|xz)(\.\d+)?$/i, '') || fileName;
    const targetFolder = prompt(
        tr('prompt_extract_folder', 'Имя папки для распаковки:'),
        `${baseName}_extracted`
    );
    if (!targetFolder) return;

    try {
        const res = await fetch('/api/burner/extract', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                source_path: sourcePath,
                target_folder: targetFolder.trim()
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
