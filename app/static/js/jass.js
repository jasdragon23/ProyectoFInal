window.addEventListener("pageshow", function () {
  if (document.body && document.body.getAttribute("data-publica") === "1") {
    return;
  }
  fetch("/sesion", { cache: "no-store", credentials: "same-origin" })
    .then(function (respuesta) {
      if (respuesta.status === 401) {
        document.documentElement.classList.add("jass-oculto");
        window.location.replace("/login");
      }
    })
    .catch(function () {});
});

document.querySelectorAll("form[data-una-vez]").forEach(function (formulario) {
  formulario.addEventListener("submit", function () {
    var boton = formulario.querySelector("button[type=submit], button:not([type])");
    if (boton) {
      boton.disabled = true;
      boton.textContent = "Procesando...";
    }
  });
});

document.querySelectorAll(".jass-stock-cant").forEach(function (campo) {
  campo.addEventListener("focus", function () {
    campo.select();
  });
});

document.querySelectorAll("[data-toggle-panel]").forEach(function (boton) {
  boton.addEventListener("click", function () {
    var panel = document.getElementById(boton.getAttribute("data-toggle-panel"));
    if (panel) {
      panel.hidden = !panel.hidden;
    }
  });
});

