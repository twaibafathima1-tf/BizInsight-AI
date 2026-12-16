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