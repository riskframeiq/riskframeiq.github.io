// Mobile menu. Without JavaScript the navigation stays visible.
const button = document.querySelector(".menu-button");
const header = document.querySelector(".site-header");
document.documentElement.classList.add("js");

function setMenu(open) {
  header.classList.toggle("open", open);
  button.setAttribute("aria-expanded", String(open));
}

button.addEventListener("click", () => setMenu(!header.classList.contains("open")));
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && header.classList.contains("open")) {
    setMenu(false);
    button.focus();
  }
});
