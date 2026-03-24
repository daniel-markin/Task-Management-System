document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector(".auth-form");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const login = form.elements["login"].value;
        const password = form.elements["password"].value;

        try {
            const response = await fetch("/sign-in", {
                method: "POST",
                headers: { "Content-Type": "application/x-www-form-urlencoded" },
                body: new URLSearchParams({ login, password })
            });

            const result = await response.json();

            if (response.ok && result.access_token) {
                console.log(result);
                localStorage.setItem("token", result.access_token);

                window.location.replace("/task-manager");
            } else {
                console.error(result);
            }
        } catch (err) {
            console.error(err);
        }
    });

    const signupBtn = document.querySelector(".btn.signup");
    if (signupBtn) {
        signupBtn.addEventListener("click", () => {
            window.location.href = "/sign-up";
        });
    }
});