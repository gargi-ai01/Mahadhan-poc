// On phones the menu is one scrolling row: bring the current item into view.
const navBar = document.querySelector(".admin-nav");
const currentLink = navBar?.querySelector(".is-active");
if (currentLink) navBar.scrollLeft = currentLink.offsetLeft - navBar.clientWidth / 3;
