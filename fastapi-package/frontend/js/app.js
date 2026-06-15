const API_BASE_URL = '/api';

const getToken = () => localStorage.getItem('hb_token');
const saveToken = t => localStorage.setItem('hb_token', t);
const removeToken = () => localStorage.removeItem('hb_token');
const isAuthenticated = () => !!getToken();

async function apiFetch(endpoint, options = {}) {
    options.headers = options.headers || {};
    const token = getToken();
    if (token) options.headers['Authorization'] = `Bearer ${token}`;
    
    if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(options.body);
    }
    const res = await fetch(API_BASE_URL + endpoint, options);
    if (res.status === 401) {
        removeToken();
        if (location.pathname.includes('profile')) location.href = 'login.html';
    }
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Ошибка запроса');
    return data;
}

function showToast(message, type = 'info') {
    let box = document.getElementById('toast-box');
    if (!box) {
        box = document.createElement('div');
        box.id = 'toast-box';
        box.style.cssText = 'position:fixed;bottom:20px;right:20px;z-index:9999;display:flex;flex-direction:column;gap:10px;';
        document.body.appendChild(box);
    }
    const t = document.createElement('div');
    const bg = type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#d97706';
    t.style.cssText = `padding:12px 20px;color:white;border-radius:8px;font-weight:bold;box-shadow:0 4px 10px rgba(0,0,0,0.15);background:${bg};transition:0.3s;`;
    t.textContent = message;
    box.appendChild(t);
    setTimeout(() => t.remove(), 3000);
}

async function updateNavbar() {
    const nav = document.querySelector('nav');
    if (!nav) return;
    if (isAuthenticated()) {
        try {
            const u = await apiFetch('/profile');
            const av = u.avatar_path || 'https://cdn-icons-png.flaticon.com/512/149/149071.png';
            nav.innerHTML = `
                <a href="rooms.html">Номера</a>
                <a href="profile.html">Мои бронирования</a>
                <div class="user-badge-nav">
                    <img src="${av}" class="profile-avatar-nav-mini" style="width:24px;height:24px;border-radius:50%;object-fit:cover">
                    <span>${u.full_name}</span>
                </div>
                <button onclick="handleLogout()" class="btn-logout">Выйти</button>
            `;
            const path = location.pathname;
            nav.querySelectorAll('a').forEach(a => {
                if (path.includes(a.getAttribute('href'))) a.classList.add('active');
            });
            return;
        } catch { removeToken(); }
    }
    nav.innerHTML = `
        <a href="rooms.html" class="active">Номера</a>
        <a href="login.html">Войти</a>
    `;
}

function handleLogout() {
    removeToken();
    showToast('Вы вышли из системы', 'success');
    setTimeout(() => location.href = 'login.html', 1000);
}

const formatDate = d => new Date(d).toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });
const formatPrice = p => new Intl.NumberFormat('ru-RU').format(p) + ' ₸';
const getRoomTypeName = t => t === 1 ? 'Standard' : t === 2 ? 'Deluxe' : t === 3 ? 'Suite' : 'Другое';
const getRoomTypeBadgeClass = t => t === 1 ? 'badge-standard' : t === 2 ? 'badge-deluxe' : t === 3 ? 'badge-suite' : '';

document.addEventListener('DOMContentLoaded', updateNavbar);
