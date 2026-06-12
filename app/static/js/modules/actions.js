function announce(message) {
    const liveRegion = document.querySelector("[data-live-region]");
    if (!(liveRegion instanceof HTMLElement)) {
        return;
    }

    liveRegion.textContent = "";
    window.setTimeout(() => {
        liveRegion.textContent = message;
    }, 25);
}

export function initUiActions() {
    for (const control of document.querySelectorAll("[data-prefill-ip]")) {
        control.addEventListener("click", () => {
            const value = control.getAttribute("data-prefill-ip");
            const target = control.getAttribute("data-prefill-target") || "#ip-address-input";
            const input = document.querySelector(target);
            if (!(input instanceof HTMLInputElement) || !value) {
                return;
            }

            input.value = value;
            input.focus();
            input.select();
            announce(`Prefilled ${value}`);
        });
    }

    for (const control of document.querySelectorAll("[data-copy-text]")) {
        control.addEventListener("click", async () => {
            if (!(control instanceof HTMLButtonElement)) {
                return;
            }

            const value = control.dataset.copyText;
            if (!value) {
                return;
            }

            const originalLabel = control.textContent ?? "Copy";

            try {
                await navigator.clipboard.writeText(value);
                control.textContent = "Copied";
                announce(`Copied ${value}`);
            } catch {
                control.textContent = "Copy failed";
                announce("Clipboard unavailable");
            }

            window.setTimeout(() => {
                control.textContent = originalLabel;
            }, 1400);
        });
    }
}
