function switchAuthTab(tab) {
    const formLogin = document.getElementById('form-login');
    const formReg = document.getElementById('form-register');
    const tabLogin = document.getElementById('tab-login');
    const tabReg = document.getElementById('tab-register');

    if (tab === 'register') {
        formLogin.classList.add('auth-form-hidden');
        formReg.classList.remove('auth-form-hidden');
        tabLogin.classList.remove('active');
        tabReg.classList.add('active');
    } else {
        formReg.classList.add('auth-form-hidden');
        formLogin.classList.remove('auth-form-hidden');
        tabReg.classList.remove('active');
        tabLogin.classList.add('active');
    }
}

async function submitLogin(e) {
    e.preventDefault();
    const payload = {
        auth_type: document.getElementById('login-type').value,
        username: document.getElementById('login-username').value.trim(),
        password: document.getElementById('login-password').value
    };

    try {
        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.href = '/';
    } catch (err) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + err.message);
    }
}

async function submitRegister(e) {
    e.preventDefault();
    const username = document.getElementById('reg-username').value.trim();
    const password = document.getElementById('reg-password').value;
    const confirmPass = document.getElementById('reg-password-confirm').value;

    if (password !== confirmPass) {
        alert(tr('alert_pass_mismatch', 'Пароли не совпадают'));
        return;
    }

    try {
        const res = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.href = '/';
    } catch (err) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + err.message);
    }
}
