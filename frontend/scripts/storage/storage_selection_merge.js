const VOLUME_EXT_RE = /^(.+\.(?:7z|zip|tar|rar|iso))\.(\d{3,4})$/i;

function updateMergeButtonVisibility(selectedPaths) {
    const mergeBtn = document.getElementById('btn-merge-volumes');
    if (!mergeBtn) return;

    if (!Array.isArray(selectedPaths) || selectedPaths.length < 2) {
        mergeBtn.style.display = 'none';
        return;
    }

    const allAreVolumes = selectedPaths.every(p => {
        const fileName = p.split('/').pop() || '';
        return VOLUME_EXT_RE.test(fileName);
    });

    mergeBtn.style.display = allAreVolumes ? 'inline-flex' : 'none';
}

async function mergeSelectedVolumes() {
    const selected = getSelectedStoragePaths();
    if (selected.length < 2) {
        alert(tr('storage_merge_min_two', 'Выберите минимум два тома архива (.001, .002...)'));
        return;
    }

    const firstFile = (selected[0].split('/').pop() || '');
    const match = firstFile.match(VOLUME_EXT_RE);
    const defaultOutName = match ? match[1] : 'merged_archive.7z';

    const outName = prompt(
        tr('storage_merge_prompt_name', 'Имя итогового объединённого архива:'),
        defaultOutName
    );
    if (!outName || !outName.trim()) return;

    const extractAfter = confirm(
        tr(
            'storage_merge_confirm_extract',
            'Распаковать объединённый архив сразу после склейки?\n\nОК — склеить и распаковать\nОтмена — только склеить в один файл'
        )
    );

    try {
        const res = await fetch('/api/burner/merge-volumes', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                paths: selected,
                output_name: outName.trim(),
                extract_after: extractAfter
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
