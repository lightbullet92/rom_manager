function openCreateUserModal() {
    document.getElementById('new-user-login').value = '';
    document.getElementById('new-user-pass').value = '';
    document.getElementById('new-user-role').value = 'user';
    document.getElementById('create-user-modal').style.display = 'flex';
}

function closeCreateUserModal() {
    document.getElementById('create-user-modal').style.display = 'none';
}

async function loadLocalUsers() {
    const tbody = document.getElementById('users-tbody');
    if (!tbody) return;

    try {
        const res = await fetch('/api/admin/users');
        if (!res.ok) return;
        const data = await res.json();
        const users = data.users || [];

        tbody.innerHTML = users.map(u => {
            const safeName = u.username.replace(/'/g, "\\'");
            const nextRole = u.role === 'admin' ? 'user' : 'admin';
            return `
                <tr>
                    <td><strong>${u.username}</strong></td>
                    <td>
                        <span class="role-badge ${u.role === 'admin' ? 'role-badge-admin' : 'role-badge-user'}">
                            ${u.role}
                        </span>
                    </td>
                    <td>
                        <span class="${u.is_active ? 'user-status-active' : 'user-status-blocked'}">
                            ${u.is_active ? tr('status_active', 'Активен') : tr('status_blocked', 'Заблокирован')}
                        </span>
                    </td>
                    <td class="users-actions-cell">
                        <button class="btn-secondary btn-settings-sm" onclick="toggleUserRole(${u.id}, '${nextRole}')">
                            ${u.role === 'admin' ? '→ user' : '→ admin'}
                        </button>
                        <button class="btn-secondary btn-settings-sm" onclick="resetUserPassword(${u.id}, '${safeName}')">
                            ${tr('btn_password', 'Пароль')}
                        </button>
                        <button class="btn-danger btn-settings-sm" onclick="deleteLocalUserAccount(${u.id}, '${safeName}')">
                            ${tr('btn_delete', 'Удалить')}
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
    } catch (_) {}
}

async function submitCreateUser() {
    const username = document.getElementById('new-user-login').value.trim();
    const password = document.getElementById('new-user-pass').value;
    const role = document.getElementById('new-user-role').value;

    if (!username || password.length < 6) {
        alert(tr('alert_user_fields', 'Введите логин (мин. 3 символа) и пароль (мин. 6 символов)'));
        return;
    }

    try {
        const res = await fetch('/api/admin/users', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password, role })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        closeCreateUserModal();
        loadLocalUsers();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function toggleUserRole(userId, newRole) {
    try {
        const res = await fetch(`/api/admin/users/${userId}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ role: newRole })
        });
        if (!res.ok) {
            const data = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        loadLocalUsers();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function resetUserPassword(userId, username) {
    const newPassword = prompt(`${tr('prompt_new_pass', 'Новый пароль для пользователя')} "${username}" (мин. 6 символов):`);
    if (!newPassword) return;

    try {
        const res = await fetch(`/api/admin/users/${userId}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ new_password: newPassword })
        });
        if (!res.ok) {
            const data = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(tr('pass_updated_ok', 'Пароль успешно обновлён!'));
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function deleteLocalUserAccount(userId, username) {
    if (!confirm(`${tr('confirm_delete_user', 'Удалить пользователя')} "${username}"?`)) return;
    try {
        const res = await fetch(`/api/admin/users/${userId}`, { method: 'DELETE' });
        if (!res.ok) {
            const data = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        loadLocalUsers();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
