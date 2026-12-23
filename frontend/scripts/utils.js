function tr(key, fallback) {
    const dict = window.I18N || {};
    return dict[key] !== undefined ? dict[key] : fallback;
}

function formatBytes(bytes) {
    const units = Array.isArray(window.I18N?.size_units)
        ? window.I18N.size_units
        : ['Б', 'КБ', 'МБ', 'ГБ', 'ТБ'];

    if (!bytes || bytes <= 0) {
        return `0 ${units[0]}`;
    }

    const k = 1024;
    const i = Math.min(Math.floor(Math.log(bytes) / Math.log(k)), units.length - 1);
    return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${units[i]}`;
}

async function logoutUser() {
    try {
        await fetch('/api/auth/logout', { method: 'POST' });
    } catch (_) {}
    window.location.href = '/login';
}

const logout = logoutUser;

function updateFileLabel(input, labelId, isMultiple = false) {
    const span = document.getElementById(labelId);
    if (!span) return;
    if (!input.files || input.files.length === 0) {
        span.textContent = tr('file_not_chosen', 'Файл не выбран');
        return;
    }
    if (isMultiple && input.files.length > 1) {
        span.textContent = `${tr('files_chosen_count', 'Выбрано файлов')}: ${input.files.length}`;
    } else {
        span.textContent = input.files[0].name;
    }
}
