document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".quantity-control").forEach((control) => {
        const input = control.querySelector(".quantity-input");
        const minus = control.querySelector(".quantity-minus");
        const plus = control.querySelector(".quantity-plus");

        if (!input || !minus || !plus) {
            return;
        }

        const clamp = (value) => {
            const min = Number.parseInt(input.min || "0", 10);
            const max = Number.parseInt(input.max || "9999", 10);
            const fallback = Number.parseInt(input.value || String(min), 10);
            const parsed = Number.isNaN(value) ? fallback : value;
            return Math.min(Math.max(parsed, min), max);
        };

        minus.addEventListener("click", () => {
            input.value = clamp(Number.parseInt(input.value || "0", 10) - 1);
        });

        plus.addEventListener("click", () => {
            input.value = clamp(Number.parseInt(input.value || "0", 10) + 1);
        });

        input.addEventListener("change", () => {
            input.value = clamp(Number.parseInt(input.value || "0", 10));
        });
    });

    document.querySelectorAll(".needs-validation").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }

            form.classList.add("was-validated");
        });
    });

    const searchInput = document.querySelector('.navbar input[type="search"]');
    if (searchInput) {
        searchInput.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                searchInput.value = "";
            }
        });
    }
});
