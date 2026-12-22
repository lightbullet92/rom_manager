let tasksCache = [];

function getStatusMeta(status) {
    const map = {
        pending: { label: tr('task_status_pending', 'В очереди'), cls: 'task-status-pending' },
        running: { label: tr('task_status_running', 'Выполняется'), cls: 'task-status-running' },
        completed: { label: tr('task_status_completed', 'Завершено'), cls: 'task-status-completed' },
        failed: { label: tr('task_status_failed', 'Ошибка'), cls: 'task-status-failed' },
        cancelled: { label: tr('task_status_cancelled', 'Отменено'), cls: 'task-status-cancelled' }
    };
    return map[status] || { label: status, cls: 'task-status-pending' };
}

function renderTasksList() {
    const container = document.getElementById('tasks-container');
    if (!container) return;

    if (!tasksCache || tasksCache.length === 0) {
        container.innerHTML = `
            <div class="card">
                <h3>${tr('tasks_empty_title', 'Очередь пуста')}</h3>
                <p class="tasks-empty-desc">${tr('tasks_empty_desc', 'Активных и завершенных задач пока нет.')}</p>
            </div>`;
        return;
    }

    container.innerHTML = tasksCache.map(task => {
        const st = getStatusMeta(task.status);
        const isRunning = task.status === 'running' || task.status === 'pending';
        return `
            <div class="card" id="task-card-${task.id}">
                <div class="task-header">
                    <div>
                        <strong>${task.description}</strong>
                        <span class="task-device-tag">[${task.device}] #${task.id}</span>
                    </div>
                    <span id="task-badge-${task.id}" class="task-badge ${st.cls}">${st.label}</span>
                </div>

                <div class="task-progress-track">
                    <div id="task-bar-${task.id}" class="task-progress-fill ${task.status === 'failed' ? 'failed' : ''}" style="width: ${task.progress}%;"></div>
                </div>

                <div class="task-footer">
                    <span id="task-msg-${task.id}" class="task-message-text">${task.message} (${task.progress}%)</span>
                    <div id="task-actions-${task.id}">
                        <span>${tr('tasks_created', 'Создано')}: ${task.created_at}</span>
                        ${isRunning ? `<button class="btn-task-cancel" onclick="cancelTask('${task.id}')">${tr('tasks_cancel', 'Отменить')}</button>` : ''}
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function applySingleTaskUpdate(updatedTask) {
    const idx = tasksCache.findIndex(t => t.id === updatedTask.id);
    if (idx === -1) {
        tasksCache.unshift(updatedTask);
        renderTasksList();
        return;
    }

    const prevStatus = tasksCache[idx].status;
    tasksCache[idx] = updatedTask;

    if (prevStatus !== updatedTask.status) {
        renderTasksList();
        return;
    }

    const bar = document.getElementById(`task-bar-${updatedTask.id}`);
    const msg = document.getElementById(`task-msg-${updatedTask.id}`);
    if (bar) bar.style.width = `${updatedTask.progress}%`;
    if (msg) msg.textContent = `${updatedTask.message} (${updatedTask.progress}%)`;
}

async function loadTasks() {
    const container = document.getElementById('tasks-container');
    try {
        const res = await fetch('/api/tasks');
        if (!res.ok) {
            const errText = await res.text();
            throw new Error(`HTTP ${res.status}: ${errText}`);
        }
        const data = await res.json();
        tasksCache = data.tasks || [];
        renderTasksList();
    } catch (e) {
        if (container) {
            container.innerHTML = `<div class="card"><p class="tasks-error-msg">${tr('err_prefix', 'Ошибка')}: ${e.message}</p></div>`;
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    loadTasks();
    connectTasksWebSocket();
});
