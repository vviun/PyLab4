export function initFlashDismiss() {
    for (const button of document.querySelectorAll("[data-dismiss-flash]")) {
        button.addEventListener("click", () => {
            const flash = button.closest(".flash");
            if (flash) {
                flash.remove();
            }
        });
    }
}
