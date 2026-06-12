import { initUiActions } from "./modules/actions.js";
import { initFlashDismiss } from "./modules/flash.js";
import { initForms } from "./modules/forms.js";

document.addEventListener("DOMContentLoaded", () => {
    initFlashDismiss();
    initForms();
    initUiActions();
});
