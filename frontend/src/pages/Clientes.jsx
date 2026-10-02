import { useEffect, useState } from "react";

const API =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";

const CACHE_KEY = "fibercrm_clientes";

function normalizarTexto(texto = "") {
  return String(texto ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}

function formatCurrency(valor) {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(Number(valor) || 0);
}

function Clientes({
  onEditarCotizacion,
  onNuevaCotizacion,
  onNuevaEntrega,
}) {
  const [clientes, setClientes] = useState(() => {
    try {
      const guardados =
        localStorage.getItem(CACHE_KEY);

      if (guardados) {
        const datos = JSON.parse(guardados);

        if (Array.isArray(datos)) {
          return datos.filter(
            (cliente) =>
              cliente &&
              typeof cliente === "object"
          );
        }
      }
    } catch (error) {
      console.error(
        "Error leyendo clientes guardados:",
        error
      );
    }

    return [];
  });

  const [busqueda, setBusqueda] = useState("");
  const [clienteSeleccionado, setClienteSeleccionado] =
    useState(null);

  const [cotizacionesCliente, setCotizacionesCliente] =
    useState([]);

  const [cargandoCotizaciones, setCargandoCotizaciones] =
    useState(false);

  const [mostrarFormulario, setMostrarFormulario] =
    useState(false);

  const [clienteEditando, setClienteEditando] =
    useState(null);

  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);

  const [formulario, setFormulario] = useState({
    nombre_empresa: "",
    nit: "",
    ciudad: "",
    direccion: "",
    telefono: "",
    correo: "",
    observaciones: "",
  });

  useEffect(() => {
    cargarClientes();
  }, []);

  async function verCotizacionesCliente(cliente) {
    if (!cliente) {
      return;
    }

    try {
      setClienteSeleccionado(cliente);
      setCargandoCotizaciones(true);
      setCotizacionesCliente([]);
      setError("");

      const respuesta = await fetch(
        `${API}/cotizaciones`
      );

      if (!respuesta.ok) {
        throw new Error(
          "No se pudieron cargar las cotizaciones"
        );
      }

      const datos = await respuesta.json();

      if (!Array.isArray(datos)) {
        throw new Error(
          "La respuesta de cotizaciones no es válida"
        );
      }

      const nombreCliente =
        normalizarTexto(
          cliente.nombre_empresa
        );

      const filtradas = datos.filter(
        (cotizacion) => {
          if (
            !cotizacion ||
            typeof cotizacion !== "object"
          ) {
            return false;
          }

          const coincideId =
            Number(cotizacion.cliente_id) ===
            Number(cliente.id);

          const nombreCotizacion =
            normalizarTexto(
              cotizacion.cliente ||
                cotizacion.nombre_cliente ||
                cotizacion.cliente_nombre ||
                ""
            );

          const coincideNombre =
            nombreCotizacion &&
            nombreCotizacion === nombreCliente;

          return coincideId || coincideNombre;
        }
      );

      setCotizacionesCliente(filtradas);
    } catch (err) {
      console.error(
        "ERROR CARGANDO COTIZACIONES DEL CLIENTE:",
        err
      );

      setError(
        err?.message ||
          "No se pudieron cargar las cotizaciones."
      );
    } finally {
      setCargandoCotizaciones(false);
    }
  }

  function cerrarCotizacionesCliente() {
    setClienteSeleccionado(null);
    setCotizacionesCliente([]);
  }

  async function cargarClientes() {
    try {
      setCargando(true);
      setError("");

      const respuesta = await fetch(
        `${API}/clientes`
      );

      if (!respuesta.ok) {
        throw new Error(
          "No se pudieron cargar los clientes"
        );
      }

      const datos = await respuesta.json();

      if (!Array.isArray(datos)) {
        throw new Error(
          "La respuesta de clientes no es válida"
        );
      }

      const clientesValidos = datos.filter(
        (cliente) =>
          cliente &&
          typeof cliente === "object"
      );

      setClientes(clientesValidos);

      localStorage.setItem(
        CACHE_KEY,
        JSON.stringify(clientesValidos)
      );
    } catch (err) {
      console.error(
        "ERROR CARGANDO CLIENTES:",
        err
      );

      setError(
        err?.message ||
          "No se pudieron cargar los clientes."
      );
    } finally {
      setCargando(false);
    }
  }

  function manejarCambio(e) {
    const { name, value } = e.target;

    setFormulario((anterior) => ({
      ...anterior,
      [name]: value,
    }));
  }

  function manejarBusqueda(e) {
    const valor = e.target.value;

    setBusqueda(valor);
    setClienteSeleccionado(null);
    setCotizacionesCliente([]);

    const textoNormalizado =
      normalizarTexto(valor);

    if (!textoNormalizado) {
      return;
    }

    const clienteExacto =
      clientes.find(
        (cliente) =>
          cliente &&
          normalizarTexto(
            cliente.nombre_empresa
          ) === textoNormalizado
      );

    if (clienteExacto) {
      verCotizacionesCliente(
        clienteExacto
      );
    }
  }

  function nuevoCliente() {
    setClienteEditando(null);

    setFormulario({
      nombre_empresa: "",
      nit: "",
      ciudad: "",
      direccion: "",
      telefono: "",
      correo: "",
      observaciones: "",
    });

    setMensaje("");
    setError("");
    setMostrarFormulario(true);
  }

  function editarCliente(cliente) {
    if (!cliente) {
      return;
    }

    setClienteEditando(cliente);

    setFormulario({
      nombre_empresa:
        cliente.nombre_empresa || "",
      nit: cliente.nit || "",
      ciudad: cliente.ciudad || "",
      direccion: cliente.direccion || "",
      telefono: cliente.telefono || "",
      correo: cliente.correo || "",
      observaciones:
        cliente.observaciones || "",
    });

    setMensaje("");
    setError("");
    setMostrarFormulario(true);
  }

  function cancelarFormulario() {
    setMostrarFormulario(false);
    setClienteEditando(null);

    setFormulario({
      nombre_empresa: "",
      nit: "",
      ciudad: "",
      direccion: "",
      telefono: "",
      correo: "",
      observaciones: "",
    });
  }

  async function guardarCliente(e) {
    e.preventDefault();

    try {
      setMensaje("");
      setError("");

      if (!formulario.nombre_empresa.trim()) {
        throw new Error(
          "El nombre de la empresa es obligatorio."
        );
      }

      const url = clienteEditando
        ? `${API}/clientes/${clienteEditando.id}`
        : `${API}/clientes`;

      const metodo = clienteEditando
        ? "PUT"
        : "POST";

      const cuerpo = {
        ...formulario,

        nombre_empresa:
          formulario.nombre_empresa.trim(),

        nit:
          formulario.nit.trim() || null,

        ciudad:
          formulario.ciudad.trim() || null,

        direccion:
          formulario.direccion.trim() || null,

        telefono:
          formulario.telefono.trim() || null,

        correo:
          formulario.correo.trim() || null,

        observaciones:
          formulario.observaciones.trim() ||
          null,
      };

      const respuesta = await fetch(url, {
        method: metodo,

        headers: {
          "Content-Type":
            "application/json",
        },

        body: JSON.stringify(cuerpo),
      });

      const datos = await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(
          datos.detail ||
            "No se pudo guardar el cliente"
        );
      }

      setMensaje(
        clienteEditando
          ? "Cliente actualizado correctamente."
          : "Cliente creado correctamente."
      );

      setMostrarFormulario(false);
      setClienteEditando(null);

      await cargarClientes();
    } catch (err) {
      console.error(
        "ERROR GUARDANDO CLIENTE:",
        err
      );

      setError(
        err?.message ||
          "No se pudo guardar el cliente."
      );
    }
  }

  async function eliminarCliente(id) {
  const confirmar = window.confirm(
    "¿Está seguro de que desea eliminar este cliente?"
  );

  if (!confirmar) {
    return;
  }

  try {
    setMensaje("");
    setError("");

    const respuesta = await fetch(
      `${API}/clientes/${id}`,
      {
        method: "DELETE",
      }
    );

    const texto = await respuesta.text();

    let datos = {};

    try {
      datos = texto
        ? JSON.parse(texto)
        : {};
    } catch {
      datos = {};
    }

    if (!respuesta.ok) {
      const mensajeError =
        datos.detail ||
        `No se pudo eliminar el cliente. Error ${respuesta.status}.`;

      setError(mensajeError);

      window.alert(mensajeError);

      return;
    }

    setMensaje(
      "Cliente eliminado correctamente."
    );

    await cargarClientes();
  } catch (err) {
    console.error(
      "ERROR ELIMINANDO CLIENTE:",
      err
    );

    const mensajeError =
      err.message ||
      "No se pudo eliminar el cliente.";

    setError(mensajeError);

    window.alert(mensajeError);
  }
}

  const clientesFiltrados =
    clientes.filter((cliente) => {
      if (
        !cliente ||
        typeof cliente !== "object"
      ) {
        return false;
      }

      const texto =
        normalizarTexto(busqueda);

      if (!texto) {
        return true;
      }

      return (
        normalizarTexto(
          cliente.nombre_empresa
        ).includes(texto) ||
        normalizarTexto(
          cliente.nit
        ).includes(texto) ||
        normalizarTexto(
          cliente.ciudad
        ).includes(texto) ||
        normalizarTexto(
          cliente.correo
        ).includes(texto)
      );
    });

  const clientesSugeridos =
    busqueda.trim()
      ? clientes
          .filter((cliente) => {
            if (
              !cliente ||
              typeof cliente !== "object"
            ) {
              return false;
            }

            const texto =
              normalizarTexto(
                busqueda
              );

            const nombre =
              normalizarTexto(
                cliente.nombre_empresa
              );

            return nombre.startsWith(texto);
          })
          .slice(0, 8)
      : [];

  return (
    <div className="clientes-page">

      {/* =====================================================
          ENCABEZADO
      ===================================================== */}

      <div className="page-header clientes-header">

        <div>

          <div className="page-kicker">
            CRM / BASE DE CLIENTES
          </div>

          <h1>Clientes</h1>

          <p>
            Gestión de clientes de FiberCRM AI
          </p>

        </div>

        <button
          type="button"
          className="primary-button clientes-primary-button"
          onClick={nuevoCliente}
        >
          + Nuevo cliente
        </button>

      </div>

      {/* =====================================================
          MENSAJES
      ===================================================== */}

      {mensaje && (
        <div className="success-box">
          {mensaje}
        </div>
      )}

      {error && (
        <div className="error-box">
          {error}
        </div>
      )}

      {/* =====================================================
          MÉTRICAS
      ===================================================== */}

      <div className="cards-grid clientes-cards">

        <MetricCard
          titulo="Clientes registrados"
          valor={clientes.length}
          tipo="cyan"
        />

        <MetricCard
          titulo="Resultados"
          valor={clientesFiltrados.length}
          tipo="violet"
        />

        <MetricCard
          titulo="Activos"
          valor={
            clientes.filter(
              (cliente) =>
                cliente &&
                (cliente.estado ||
                  "Activo") ===
                  "Activo"
            ).length
          }
          tipo="mint"
        />

        <MetricCard
          titulo="Ciudades"
          valor={
            new Set(
              clientes
                .map(
                  (cliente) =>
                    cliente?.ciudad
                )
                .filter(Boolean)
            ).size
          }
          tipo="gold"
        />

      </div>

      {/* =====================================================
          BUSCADOR
      ===================================================== */}

      <div
        className="panel-card clientes-search-panel"
        style={{
          overflow: "visible",
          position: "relative",
          zIndex: 1000,
        }}
      >

        <div className="table-toolbar">

          <div>

            <span className="panel-kicker">
              CONSULTA DE CLIENTES
            </span>

            <h2>
              Buscar cliente
            </h2>

          </div>

          <div className="table-count">
            {clientesFiltrados.length} registros
          </div>

        </div>

        <div className="search-container">

          <input
            type="text"
            list="clientes-sugerencias"
            placeholder="Escribe las primeras letras del cliente..."
            value={busqueda}
            onChange={manejarBusqueda}
            className="search-input"
            autoComplete="off"
          />

          <datalist id="clientes-sugerencias">

            {clientesSugeridos.map(
              (cliente) => (
                <option
                  key={`${cliente.id}-${cliente.nombre_empresa}`}
                  value={
                    cliente.nombre_empresa ||
                    ""
                  }
                >
                  {cliente.nit || "Sin NIT"}
                  {" — "}
                  {cliente.ciudad ||
                    "Sin ciudad"}
                </option>
              )
            )}

          </datalist>

        </div>

      </div>

      {/* =====================================================
          COTIZACIONES DEL CLIENTE SELECCIONADO
      ===================================================== */}

      {clienteSeleccionado && (
        <div className="panel-card cliente-cotizaciones-panel">

          <div className="table-toolbar">

            <div>

              <span className="panel-kicker">
                HISTORIAL COMERCIAL
              </span>

              <h2>
                Cotizaciones de{" "}
                {
                  clienteSeleccionado.nombre_empresa
                }
              </h2>

            </div>

            <div className="action-buttons">

              <button
                type="button"
                onClick={() =>
                  onNuevaCotizacion(
                    clienteSeleccionado
                  )
                }
                className="primary-button"
              >
                + Nueva cotización
              </button>

              <button
                type="button"
                onClick={() =>
                  onNuevaEntrega(
                    clienteSeleccionado
                  )
                }
                className="action-view"
              >
                + Nueva entrega
              </button>

              <button
                type="button"
                onClick={
                  cerrarCotizacionesCliente
                }
                className="secondary-button"
              >
                Cerrar
              </button>

            </div>

          </div>

          {cargandoCotizaciones && (
            <div className="loading-indicator">
              Cargando cotizaciones...
            </div>
          )}

          {!cargandoCotizaciones &&
            cotizacionesCliente.length ===
              0 && (
              <div className="empty-state">

                <div className="empty-icon">
                  ◇
                </div>

                <strong>
                  No hay cotizaciones para este cliente
                </strong>

                <span>
                  Este cliente todavía no tiene
                  cotizaciones registradas.
                </span>

              </div>
            )}

          {!cargandoCotizaciones &&
            cotizacionesCliente.length >
              0 && (
              <div className="table-wrapper">

                <table className="data-table">

                  <thead>

                    <tr>
                      <th>Cotización</th>
                      <th>Valor</th>
                      <th>Estado</th>
                      <th>Fecha</th>
                      <th>Descripción</th>
                      <th>Acciones</th>
                    </tr>

                  </thead>

                  <tbody>

                    {cotizacionesCliente.map(
                      (cotizacion) => (
                        <tr
                          key={cotizacion.id}
                        >

                          <td>

                            <button
                              type="button"
                              onClick={() =>
                                onEditarCotizacion(
                                  cotizacion
                                )
                              }
                              style={{
                                background:
                                  "none",
                                border:
                                  "none",
                                padding: 0,
                                color:
                                  "inherit",
                                font:
                                  "inherit",
                                fontWeight:
                                  600,
                                cursor:
                                  "pointer",
                              }}
                            >
                              {
                                cotizacion.numero_cotizacion
                              }
                            </button>

                          </td>

                          <td>
                            {formatCurrency(
                              cotizacion.valor
                            )}
                          </td>

                          <td>

                            <span className="cliente-status">

                              <span className="status-dot"></span>

                              {normalizarEstado(
                                cotizacion.estado
                              ) ||
                                "Pendiente"}

                            </span>

                          </td>

                          <td>
                            {cotizacion.fecha_cotizacion ||
                              "-"}
                          </td>

                          <td>
                            {cotizacion.descripcion ||
                              "-"}
                          </td>

                          <td>

                            <button
                              type="button"
                              onClick={() =>
                                onEditarCotizacion(
                                  cotizacion
                                )
                              }
                              className="action-edit"
                            >
                              Editar
                            </button>

                          </td>

                        </tr>
                      )
                    )}

                  </tbody>

                </table>

              </div>
            )}

        </div>
      )}

      {/* =====================================================
          FORMULARIO CLIENTE
      ===================================================== */}

      {mostrarFormulario && (
        <div className="panel-card cliente-form-panel">

          <div className="panel-title">

            <div>

              <span className="panel-kicker">
                REGISTRO DE CLIENTE
              </span>

              <h2>
                {clienteEditando
                  ? "Editar cliente"
                  : "Nuevo cliente"}
              </h2>

            </div>

          </div>

          <form onSubmit={guardarCliente}>

            <div className="form-grid">

              <Campo label="Nombre de empresa *">

                <input
                  name="nombre_empresa"
                  placeholder="Nombre de empresa"
                  value={
                    formulario.nombre_empresa
                  }
                  onChange={manejarCambio}
                  className="form-control"
                  required
                />

              </Campo>

              <Campo label="NIT">

                <input
                  name="nit"
                  placeholder="NIT"
                  value={formulario.nit}
                  onChange={manejarCambio}
                  className="form-control"
                />

              </Campo>

              <Campo label="Ciudad">

                <input
                  name="ciudad"
                  placeholder="Ciudad"
                  value={formulario.ciudad}
                  onChange={manejarCambio}
                  className="form-control"
                />

              </Campo>

              <Campo label="Dirección">

                <input
                  name="direccion"
                  placeholder="Dirección"
                  value={formulario.direccion}
                  onChange={manejarCambio}
                  className="form-control"
                />

              </Campo>

              <Campo label="Teléfono">

                <input
                  name="telefono"
                  placeholder="Teléfono"
                  value={formulario.telefono}
                  onChange={manejarCambio}
                  className="form-control"
                />

              </Campo>

              <Campo label="Correo electrónico">

                <input
                  name="correo"
                  type="email"
                  placeholder="Correo electrónico"
                  value={formulario.correo}
                  onChange={manejarCambio}
                  className="form-control"
                />

              </Campo>

              <div className="form-full">

                <Campo label="Observaciones">

                  <textarea
                    name="observaciones"
                    placeholder="Observaciones adicionales..."
                    value={
                      formulario.observaciones
                    }
                    onChange={manejarCambio}
                    rows="3"
                    className="form-control"
                  />

                </Campo>

              </div>

            </div>

            <div className="form-actions">

              <button
                type="submit"
                className="primary-button"
              >
                {clienteEditando
                  ? "Actualizar cliente"
                  : "Guardar cliente"}
              </button>

              <button
                type="button"
                onClick={
                  cancelarFormulario
                }
                className="secondary-button"
              >
                Cancelar
              </button>

            </div>

          </form>

        </div>
      )}

      {/* =====================================================
          TABLA DE CLIENTES
      ===================================================== */}

      <div
        className="panel-card clientes-table-panel"
        style={{
          position: "relative",
          zIndex: 1,
        }}
      >

        <div className="table-toolbar">

          <div>

            <span className="panel-kicker">
              BASE DE DATOS
            </span>

            <h2>
              Clientes registrados
            </h2>

          </div>

          <div className="table-count">

            {busqueda
              ? `${clientesFiltrados.length} de ${clientes.length}`
              : `Total: ${clientes.length}`}

          </div>

        </div>

        {cargando && (
          <div className="loading-indicator">
            Actualizando clientes...
          </div>
        )}

        <div className="table-wrapper">

          <table className="data-table">

            <thead>

              <tr>
                <th>Empresa</th>
                <th>NIT</th>
                <th>Ciudad</th>
                <th>Teléfono</th>
                <th>Correo</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>

            </thead>

            <tbody>

              {clientesFiltrados.map(
                (cliente) => (
                  <tr key={cliente.id}>

                    <td>

                      <button
                        type="button"
                        onClick={() =>
                          verCotizacionesCliente(
                            cliente
                          )
                        }
                        style={{
                          background:
                            "none",
                          border:
                            "none",
                          padding: 0,
                          margin: 0,
                          color:
                            "inherit",
                          font:
                            "inherit",
                          fontWeight:
                            600,
                          cursor:
                            "pointer",
                          textAlign:
                            "left",
                        }}
                      >
                        {
                          cliente.nombre_empresa
                        }
                      </button>

                    </td>

                    <td>
                      {cliente.nit || "-"}
                    </td>

                    <td>
                      {cliente.ciudad || "-"}
                    </td>

                    <td>
                      {cliente.telefono || "-"}
                    </td>

                    <td>
                      {cliente.correo || "-"}
                    </td>

                    <td>

                      <span className="cliente-status">

                        <span className="status-dot"></span>

                        {cliente.estado ||
                          "Activo"}

                      </span>

                    </td>

                    <td>

                      <div className="action-buttons">

                        <button
                          type="button"
                          onClick={() =>
                            verCotizacionesCliente(
                              cliente
                            )
                          }
                          className="action-view"
                        >
                          Cotizaciones
                        </button>

                        <button
                          type="button"
                          onClick={() =>
                            onNuevaCotizacion(
                              cliente
                            )
                          }
                          className="primary-button"
                        >
                          + Nueva cotización
                        </button>

                        <button
                          type="button"
                          onClick={() =>
                            onNuevaEntrega(
                              cliente
                            )
                          }
                          className="action-view"
                        >
                          + Nueva entrega
                        </button>

                        <button
                          type="button"
                          onClick={() =>
                            editarCliente(
                              cliente
                            )
                          }
                          className="action-edit"
                        >
                          Editar
                        </button>

                        <button
                          type="button"
                          onClick={() =>
                            eliminarCliente(
                              cliente.id
                            )
                          }
                          className="action-delete"
                        >
                          Eliminar
                        </button>

                      </div>

                    </td>

                  </tr>
                )
              )}

              {clientesFiltrados.length ===
                0 && (
                <tr>

                  <td
                    colSpan="7"
                    className="empty-state"
                  >

                    <div className="empty-icon">
                      ◇
                    </div>

                    <strong>
                      {busqueda
                        ? "No se encontraron clientes"
                        : "No hay clientes registrados"}
                    </strong>

                    <span>
                      {busqueda
                        ? "Intenta modificar el criterio de búsqueda."
                        : "Crea el primer cliente para comenzar."}
                    </span>

                  </td>

                </tr>
              )}

            </tbody>

          </table>

        </div>

      </div>

    </div>
  );
}

function Campo({ label, children }) {
  return (
    <div className="form-field">

      <label>{label}</label>

      {children}

    </div>
  );
}

function MetricCard({
  titulo,
  valor,
  tipo = "cyan",
}) {
  return (
    <div
      className={`metric-card cliente-metric ${tipo}`}
    >

      <div className="metric-top">

        <span className="metric-label">
          {titulo}
        </span>

        <span className="metric-node"></span>

      </div>

      <strong className="metric-value">
        {valor}
      </strong>

    </div>
  );
}

function normalizarEstado(estado) {
  if (
    estado === "Pendiente de aprobaci¢n" ||
    estado === "Pendiente de aprobaci¾n" ||
    estado === "Pendiente de aprobacion"
  ) {
    return "Pendiente de aprobación";
  }

  return estado;
}

export default Clientes;