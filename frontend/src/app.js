// Lógica del frontend: consulta la API a través del proxy de Nginx.
// Las rutas son relativas (/health, /api/...). Nginx las reenvía al
// servicio "api" dentro de la red de Docker Compose, por lo que el
// navegador nunca se conecta directamente al puerto 5000.

const estado = document.getElementById("estado");
const estadoTexto = document.getElementById("estado-texto");
const estadoDetalle = document.getElementById("estado-detalle");
const mensaje = document.getElementById("mensaje");
const tabla = document.getElementById("tabla");
const cuerpo = document.getElementById("tabla-cuerpo");
const filtros = document.getElementById("filtros");
const buscador = document.getElementById("buscador");

let documentosActuales = [];

async function pedirJSON(ruta) {
  const respuesta = await fetch(ruta, { headers: { Accept: "application/json" } });
  if (!respuesta.ok) throw new Error(`${ruta} respondió ${respuesta.status}`);
  return respuesta.json();
}

async function comprobarEstado() {
  try {
    const datos = await pedirJSON("/health");
    estado.className = "estado ok";
    estadoTexto.textContent = "Servicio operativo";
    estadoDetalle.textContent = `API ${datos.version} · entorno ${datos.entorno}`;
    document.getElementById("version-api").textContent = datos.version;
  } catch (error) {
    estado.className = "estado caido";
    estadoTexto.textContent = "Servicio no disponible";
    estadoDetalle.textContent = error.message;
  }
}

async function cargarCategorias() {
  const datos = await pedirJSON("/api/categorias");
  document.getElementById("total-cat").textContent = datos.total;
  datos.categorias.forEach((cat) => {
    const boton = document.createElement("button");
    boton.className = "filtro";
    boton.dataset.categoria = cat.nombre;
    boton.innerHTML = `${cat.nombre}<span>(${cat.cantidad})</span>`;
    filtros.appendChild(boton);
  });
}

async function cargarDocumentos(categoria = "") {
  const ruta = categoria ? `/api/documentos?categoria=${encodeURIComponent(categoria)}` : "/api/documentos";
  try {
    const datos = await pedirJSON(ruta);
    documentosActuales = datos.documentos;
    if (!categoria) document.getElementById("total-docs").textContent = datos.total;
    dibujarTabla();
    mensaje.className = "mensaje";
    mensaje.textContent = `${datos.total} documento(s) obtenidos desde ${ruta}`;
  } catch (error) {
    tabla.hidden = true;
    mensaje.className = "mensaje error";
    mensaje.textContent = `No fue posible obtener el catálogo: ${error.message}`;
  }
}

function dibujarTabla() {
  const texto = buscador.value.trim().toLowerCase();
  const visibles = documentosActuales.filter(
    (d) => d.titulo.toLowerCase().includes(texto) || d.codigo.toLowerCase().includes(texto)
  );
  cuerpo.innerHTML = "";
  visibles.forEach((d) => {
    const fila = document.createElement("tr");
    const claseEstado = d.estado === "Vigente" ? "vigente" : "revision";
    fila.innerHTML = `
      <td><strong>${d.codigo}</strong></td>
      <td>${d.titulo}<small>${d.descripcion}</small></td>
      <td>${d.categoria}</td>
      <td>v${d.version}</td>
      <td>${d.fecha_actualizacion}</td>
      <td>${d.area_responsable}</td>
      <td><span class="etiqueta ${claseEstado}">${d.estado}</span></td>`;
    cuerpo.appendChild(fila);
  });
  tabla.hidden = visibles.length === 0;
}

filtros.addEventListener("click", (evento) => {
  const boton = evento.target.closest(".filtro");
  if (!boton) return;
  filtros.querySelectorAll(".filtro").forEach((b) => b.classList.remove("activo"));
  boton.classList.add("activo");
  cargarDocumentos(boton.dataset.categoria);
});

buscador.addEventListener("input", dibujarTabla);

comprobarEstado();
cargarCategorias().catch(() => {});
cargarDocumentos();
setInterval(comprobarEstado, 15000);
