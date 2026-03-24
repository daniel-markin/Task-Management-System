function startEdit(row) {
    const key = row.dataset.key;
    const valueCell = row.querySelector('.value-cell');
    const current = valueCell.textContent.trim();

    valueCell.innerHTML = `<input type="text" class="edit-input" value="${current}" />`;

    const btnCell = row.querySelector('td:last-child');
    btnCell.innerHTML = `
        <button class="btn save-btn">Сохранить</button>
        <button class="btn cancel-btn">Отмена</button>
    `;

    btnCell.querySelector('.save-btn').addEventListener('click', () => {
        const newVal = valueCell.querySelector('input').value;

        fetch(`/task-manager/update/${urlPart}/${taskID}/${key}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ value: newVal })
        })
        .then(r => {
            if (!r.ok) throw new Error('Network error');
            return r.json();
        })
        .then(data => {
            valueCell.textContent = data.value ?? newVal;
            resetButtons(row);
        })
        .catch(err => {
            alert('Ошибка: ' + err.message);
            valueCell.textContent = current;
            resetButtons(row);
        });
    });

    btnCell.querySelector('.cancel-btn').addEventListener('click', () => {
        valueCell.textContent = current;
        resetButtons(row);
    });
}

function resetButtons(row) {
    row.querySelector('td:last-child').innerHTML =
        `<button class="btn edit-btn">Обновить</button>`;
}

document.getElementById('task-table').addEventListener('click', e => {
    if (e.target.classList.contains('edit-btn')) {
        startEdit(e.target.closest('tr'));
    }
});