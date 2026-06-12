export function initForms() {
    for (const form of document.querySelectorAll("[data-loading-form]")) {
        form.addEventListener("submit", () => {
            const ipInput = form.querySelector("input[name='ip_address']");
            if (ipInput instanceof HTMLInputElement) {
                ipInput.value = ipInput.value.trim();
            }

            const submitButton = form.querySelector("button[type='submit']");
            if (!(submitButton instanceof HTMLButtonElement)) {
                return;
            }

            submitButton.classList.add("is-loading");
            submitButton.disabled = true;
        });
    }

    for (const button of document.querySelectorAll("[data-password-toggle]")) {
        button.addEventListener("click", () => {
            if (!(button instanceof HTMLButtonElement)) {
                return;
            }

            const selector = button.dataset.passwordToggle;
            if (!selector) {
                return;
            }

            const input = document.querySelector(selector);
            if (!(input instanceof HTMLInputElement)) {
                return;
            }

            const nextType = input.type === "password" ? "text" : "password";
            input.type = nextType;
            button.textContent = nextType === "password" ? "Show" : "Hide";
        });
    }
}
