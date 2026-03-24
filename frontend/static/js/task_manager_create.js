document.addEventListener('DOMContentLoaded', () => {
    function fillSelect(selectEl) {
        if (!selectEl) return;
        for (let i = 1; i <= 10; i++) {
            const opt = document.createElement('option');
            opt.value = String(i);
            opt.textContent = i;
            selectEl.appendChild(opt);
        }
    }
    fillSelect(document.getElementById('complexity'));
    fillSelect(document.getElementById('workVolume'));
    fillSelect(document.getElementById('workers'));
    fillSelect(document.getElementById('dpComplexity'));
    fillSelect(document.getElementById('sdpComplexity'));
    fillSelect(document.getElementById('sdpWorkVolume'));

    const mainSelect  = document.getElementById('mainSelect');
    const pipelineDiv = document.getElementById('pipelineOptions');
    const createBtn   = document.getElementById('createBtn');
    const dpDiv               = document.getElementById('DesignPatternsOptions');
    const dpCreateBtn         = document.getElementById('dpCreateBtn');
    const sdpDiv = document.getElementById('SOLIDDesignPrinciplesOptions');
    const sdpCreateBtn         = document.getElementById('sdpCreateBtn');

    if (mainSelect) {
        mainSelect.addEventListener('change', () => {
            pipelineDiv.classList.toggle('hidden', mainSelect.value !== 'pipeline');
            dpDiv.classList.toggle('hidden', mainSelect.value !== 'design-patterns');
            sdpDiv.classList.toggle('hidden', mainSelect.value !== 'solid-design-principles');
        });
    }

    let ws;
    let wsReady = false;

    function initWebSocket() {
        const wsUrl = `ws://${location.hostname}${location.port ? ':' + location.port : ''}/ws`;
        ws = new WebSocket(wsUrl);

        ws.addEventListener('open', () => {
            wsReady = true;
        });

        ws.addEventListener('message', (event) => {
            const log = document.getElementById('wsLog');
            if (log) {
                const li = document.createElement('li');
                li.textContent = event.data;
                log.appendChild(li);
            }

            try {
                const payload = JSON.parse(event.data);
                if (payload.type && payload.task_id && payload.task_status && payload.timestamp) {
                    showTaskNotification(payload);
                }
            } catch (e) {
                console.error(e);
            }
        });

        ws.addEventListener('error', (err) => console.error('❌ Ошибка WS:', err));
        ws.addEventListener('close', (e) => {
            wsReady = false;
            setTimeout(initWebSocket, 3000);
        });
    }
    initWebSocket();

    if (createBtn) {
        createBtn.addEventListener('click', async () => {
            const taskName = mainSelect?.value ?? '';
            const diff     = Number(document.getElementById('complexity')?.value);
            const vol      = Number(document.getElementById('workVolume')?.value);
            const workers  = Number(document.getElementById('workers')?.value);

            const payload = {
                task_name: taskName,
                difficulty: diff,
                work_volume: vol,
                workers: workers
            };

            try {
                const response = await fetch('/task-manager/create/pipeline', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                if (!response.ok) throw new Error(`Server ${response.status}`);

                const result = await response.json();

                if (wsReady) {
                    ws.send(JSON.stringify({ type: 'task_created', data: payload }));
                }

                console.log('Server response:', result);
            } catch (err) {
                console.error(err);
            }
        });
    }

    if (dpCreateBtn) {
        dpCreateBtn.addEventListener('click', async () => {
        const taskName = mainSelect?.value ?? '';
        const diff     = Number(document.getElementById('dpComplexity')?.value);

        const payload = {
            task_name: taskName,
            difficulty: diff,
        };

        try {
            const response = await fetch('/task-manager/create/design-patterns', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (!response.ok) throw new Error(`Server ${response.status}`);

            const result = await response.json();

            if (wsReady) {
                ws.send(JSON.stringify({ type: 'task_created', data: payload }));
            }

            console.log('Server response (DesignPatterns):', result);
        } catch (err) {
            console.error(err);
        }
        });
    }

    if (sdpCreateBtn) {
        sdpCreateBtn.addEventListener('click', async () => {
            const taskName = mainSelect?.value ?? '';
            const diff     = Number(document.getElementById('complexity')?.value);
            const vol      = Number(document.getElementById('workVolume')?.value);

            const payload = {
                task_name: taskName,
                difficulty: diff,
                work_volume: vol,
            };

            try {
                const response = await fetch('/task-manager/create/solid-design-principles', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                if (!response.ok) throw new Error(`Server ${response.status}`);

                const result = await response.json();

                if (wsReady) {
                    ws.send(JSON.stringify({ type: 'task_created', data: payload }));
                }

                console.log('Server response:', result);
            } catch (err) {
                console.error(err);
            }
        });
    }

    function showTaskNotification(data) {
        const template = document.getElementById('notificationTemplate');
        if (!template) return;

        const note = template.cloneNode(true);
        note.id = '';
        note.classList.remove('hidden');
        note.classList.add('show');

        note.querySelector('.task_type').textContent   = data.type;
        note.querySelector('.task_id').textContent     = data.task_id;
        note.querySelector('.task_status').textContent = data.task_status;
        note.querySelector('.timestamp').textContent   = data.timestamp;

        const closeBtn = note.querySelector('.close-button');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                note.classList.remove('show');
                setTimeout(() => note.remove(), 300);
            });
        }

        document.body.appendChild(note);

        const autoHide = setTimeout(() => {
            note.classList.remove('show');
            setTimeout(() => note.remove(), 300);
        }, 15000);

        if (closeBtn) {
            closeBtn.addEventListener('click', () => clearTimeout(autoHide));
        }
    }
});