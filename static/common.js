// ChatGPT was used to discuss implementation approaches and debugging.
// The final implementation was reviewed and adapted by the author.
document.addEventListener('DOMContentLoaded', () => {
    const themeBtn = document.getElementById("themeBtn");
    themeBtn.className = document.documentElement.dataset.theme === "dark" ? "theme-btn selected" : "theme-btn";
    themeBtn.addEventListener('click', () => {

        const currentTheme = document.documentElement.dataset.theme;

        const newTheme = currentTheme === "dark" ? "light" : "dark";

        document.documentElement.dataset.theme = newTheme;

        localStorage.setItem("theme", newTheme); // store the preferred them in the localStorage

        themeBtn.classList.toggle("selected");
    });
});