document.addEventListener("DOMContentLoaded", function () {
    // 1. Show selected filename on the Upload page
    const fileInput = document.getElementById("sales-file");
    const filePreview = document.getElementById("file-name-preview");

    if (fileInput && filePreview) {
        fileInput.addEventListener("change", function () {
            if (fileInput.files.length > 0) {
                filePreview.textContent = "Selected file: " + fileInput.files[0].name;
            } else {
                filePreview.textContent = "No file selected yet.";
            }
        });
    }

    // 2. Highlight the active link in the navigation bar
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll(".nav-links a");

    navLinks.forEach(function (link) {
        if (link.getAttribute("href") === currentPath) {
            link.classList.add("active");
        }
    });
});
// ===== Dark / Light Mode Toggle (saved in localStorage) =====
document.addEventListener("DOMContentLoaded", () => {
    const toggleBtn = document.getElementById("theme-toggle");
    if (!toggleBtn) return;

    const applyTheme = (isDark) => {
        document.body.classList.toggle("dark-mode", isDark);
        toggleBtn.textContent = isDark ? "☀️ Light" : "🌙 Dark";
    };

    const savedTheme = localStorage.getItem("bizinsight_theme");
    applyTheme(savedTheme === "dark");

    toggleBtn.addEventListener("click", () => {
        const isDark = !document.body.classList.contains("dark-mode");
        localStorage.setItem("bizinsight_theme", isDark ? "dark" : "light");
        applyTheme(isDark);
    });
});
