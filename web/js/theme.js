// Thème blanc ou noir, mémorisé dans le navigateur de chacun.
//
// Ce script est chargé avant l'affichage de la page (sans « module ») :
// sinon l'écran serait blanc un instant avant de passer au noir.

{
  const CLE_THEME = "octopus-theme";
  const page = document.documentElement;

  const appliquer = (theme) => {
    page.dataset.theme = theme;
    // Le bouton annonce le thème que l'on obtient en cliquant.
    for (const bouton of document.querySelectorAll(".bouton-theme")) {
      bouton.textContent = theme === "noir" ? "Thème blanc" : "Thème noir";
    }
  };

  appliquer(localStorage.getItem(CLE_THEME) === "noir" ? "noir" : "blanc");

  document.addEventListener("DOMContentLoaded", () => {
    appliquer(page.dataset.theme);
    for (const bouton of document.querySelectorAll(".bouton-theme")) {
      bouton.addEventListener("click", () => {
        const theme = page.dataset.theme === "noir" ? "blanc" : "noir";
        localStorage.setItem(CLE_THEME, theme);
        appliquer(theme);
      });
    }
  });
}
