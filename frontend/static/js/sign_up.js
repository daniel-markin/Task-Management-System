document.addEventListener('DOMContentLoaded', () => {
    const form   = document.querySelector('.auth-form');
    const button = form.querySelector('.btn.signup');

    button.addEventListener('click', async (e) => {
        e.preventDefault();

        const payload = {
            name:     form.querySelector('#name').value.trim(),
            login:    form.querySelector('#login').value.trim(),
            password: form.querySelector('#password').value
        };

        const body = new URLSearchParams(payload);

        try {
            const response = await fetch('/sign-up', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                body: body
            });

            const result = await response.json();

            if (response.ok) {
                console.log(result);
                window.location.replace('/task-manager');
            } else {
                console.error(result);
            }
        } catch (err) {
            console.error(err);
        }
    });
});