document.addEventListener('DOMContentLoaded', () => {
    const createButton = document.getElementById('createButton');
    if (createButton) {
        createButton.addEventListener('click', () => {
            window.location.href = 'task-manager/create';
        });
    }

    const readButton = document.getElementById('readButton');
    if (readButton) {
        readButton.addEventListener('click', () => {
            window.location.href = 'task-manager/read';
        });
    }

    const updateButton = document.getElementById('updateButton');
    if (updateButton) {
        updateButton.addEventListener('click', () => {
            window.location.href = 'task-manager/update';
        });
    }

    const deleteButton = document.getElementById('deleteButton');
    if (deleteButton) {
        deleteButton.addEventListener('click', () => {
            window.location.href = 'task-manager/delete';
        });
    }
});