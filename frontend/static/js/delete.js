document.addEventListener('DOMContentLoaded', () => {
    const table   = document.getElementById('some-table');
    const emptyDiv = document.getElementById('empty');

    if (!table) {
        emptyDiv.style.display = 'block';
        return;
    }

    const rows = table.querySelectorAll('tbody tr');
    if (rows.length === 0) {
        table.style.display = 'none';
        emptyDiv.style.display = 'block';
    }
});


window.goToDelete = async function (btnElement, destination, pipelineId) {
    if (!confirm(`Удалить задачу ${pipelineId}?`)) return;

    try {
        const response = await fetch(
            `/task-manager/delete/${destination}/${pipelineId}`,
            { method: 'DELETE', credentials: 'same-origin' }
        );
        const data = await response.json();

        if (!response.ok || !data.success) {
            alert(data.message || 'Не удалось удалить задачу');
            return;
        }

        const row = btnElement.closest('tr');
        if (row) row.remove();

        const table   = document.getElementById('some-table');
        const emptyDiv = document.getElementById('empty');

        const remainingRows = table?.querySelectorAll('tbody tr').length ?? 0;

        if (remainingRows === 0) {
            if (table) table.style.display = 'none';
            emptyDiv.style.display = 'block';
        }

        console.log(`pipeline ${pipelineId} deleted`);
    } catch (err) {
        console.error(err);
    }
};