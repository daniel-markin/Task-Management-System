document.addEventListener('DOMContentLoaded', () => {
    const select = document.getElementById('mainSelect');
    const btn    = document.getElementById('action-button');

    select.addEventListener('change', () => {
        btn.style.display = select.value ? 'inline-block' : 'none';
    });

        
    btn.addEventListener('click', () => {
        const value  = select.value;
        const action = btn.dataset.action;
        const url    = `/task-manager/${action}/${value}`;
        window.location.href = url;
    });
});