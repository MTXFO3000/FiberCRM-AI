import { useEffect, useState } from "react";

const API =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";

function Cotizaciones({
  cotizacionParaEditar,
  limpiarCotizacionParaEditar,
  clienteParaNuevaCotizacion,
  limpiarClienteParaNuevaCotizacion,
  onNuevaVenta,
  onNuevaEntrega,
}) {
  const [cotizaciones, setCotizaciones] = useState([]);
  const [clientes, setClientes] = useState([]);

  const [busqueda, setBusqueda] = useState("");
  const [busquedaCliente, setBusquedaCliente] =
    useState("");

  const [mostrarFormulario, setMostrarFormulario] =
    useState(false);

  const [cotizacionEditando, setCotizacionEditando] =
    useState(null);

  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState("");

  const [formulario, setFormulario] = useState({
    cliente_id: "",
    numero_cotizacion: "",
    valor: "",
    estado: "Pendiente de aprobación",
    descripcion: "",
    fecha_cierre: "",
    observaciones: "",
  });

  useEffect(() => {
    cargarDatos();
  }, []);

  useEffect(() => {
    if (
      cotizacionParaEditar &&
      clientes.length > 0
    ) {
      editarCotizacion(cotizacionParaEditar);

      if (limpiarCotizacionParaEditar) {
        limpiarCotizacionParaEditar();
      }
    }
  }, [
    cotizacionParaEditar,
    clientes,
    limpiarCotizacionParaEditar,
  ]);

  useEffect(() => {
    if (
      clienteParaNuevaCotizacion &&
      clientes.length > 0 &&
      !cotizacionParaEditar
    ) {
      nuevaCotizacion(
        clienteParaNuevaCotizacion
      );

      if (limpiarClienteParaNuevaCotizacion) {
        limpiarClienteParaNuevaCotizacion();
      }
    }
  }, [
    clienteParaNuevaCotizacion,
    clientes,
    cotizacionParaEditar,
    limpiarClienteParaNuevaCotizacion,
  ]);

  async function cargarDatos() {
    try {
      setError("");

      const [
        respuestaCotizaciones,
        respuestaClientes,
      ] = await Promise.all([
        fetch(`${API}/cotizaciones`),
        fetch(`${API}/clientes`),
      ]);

      if (!respuestaCotizaciones.ok) {
        throw new Error(
          "No se pudieron cargar las cotizaciones"
        );
      }

      if (!respuestaClientes.ok) {
        throw new Error(
          "No se pudieron cargar los clientes"
        );
      }

      const datosCotizaciones =
        await respuestaCotizaciones.json();

      const datosClientes =
        await respuestaClientes.json();

      const cotizacionesValidas =
        Array.isArray(datosCotizaciones)
          ? datosCotizaciones.filter(
              (cotizacion) =>
                cotizacion &&
                typeof cotizacion ===
                  "object"
            )
          : [];

      const clientesValidos =
        Array.isArray(datosClientes)
          ? datosClientes.filter(
              (cliente) =>
                cliente &&
                typeof cliente === "object"
            )
          : [];

      setCotizaciones(
        cotizacionesValidas
      );

      setClientes(clientesValidos);
    } catch (err) {
      console.error(
        "ERROR CARGANDO COTIZACIONES:",
        err
      );

      setError(
        err?.message ||
          "No se pudieron cargar los datos."
      );
    }
  }

  function manejarCambio(e) {
    const { name, value } = e.target;

    setFormulario((anterior) => ({
      ...anterior,
      [name]: value,
    }));
  }

  function nuevaCotizacion(
    clienteInicial = null
  ) {
    setCotizacionEditando(null);

    const clienteInicialId = clienteInicial
      ? String(clienteInicial.id)
      : "";

    setFormulario({
      cliente_id: clienteInicialId,
      numero_cotizacion: "",
      valor: "",
      estado: "Pendiente de aprobación",
      descripcion: "",
      fecha_cierre: "",
      observaciones: "",
    });

    setBusquedaCliente(
      clienteInicial
        ? clienteInicial.nombre_empresa ||
            ""
        : ""
    );

    setMensaje("");
    setError("");
    setMostrarFormulario(true);
  }

  function editarCotizacion(cotizacion) {
    if (!cotizacion) {
      return;
    }

    const clienteEncontrado =
      clientes.find(
        (cliente) =>
          Number(cliente.id) ===
          Number(
            cotizacion.cliente_id
          )
      ) ||
      clientes.find(
        (cliente) =>
          normalizarTexto(
            cliente.nombre_empresa
          ) ===
          normalizarTexto(
            cotizacion.cliente
          )
      );

    setCotizacionEditando(
      cotizacion
    );

    setFormulario({
      cliente_id: clienteEncontrado
        ? String(clienteEncontrado.id)
        : "",

      numero_cotizacion:
        cotizacion.numero_cotizacion ||
        "",

      valor:
        cotizacion.valor ?? "",

      estado:
        normalizarEstado(
          cotizacion.estado
        ),

      descripcion:
        cotizacion.descripcion || "",

      fecha_cierre:
        cotizacion.fecha_cierre ||
        "",

      observaciones:
        cotizacion.observaciones ||
        "",
    });

    setBusquedaCliente(
      clienteEncontrado
        ? clienteEncontrado.nombre_empresa
        : cotizacion.cliente || ""
    );

    setMensaje("");
    setError("");
    setMostrarFormulario(true);
  }

  function manejarBusquedaCliente(e) {
    const texto = e.target.value;

    setBusquedaCliente(texto);

    const textoNormalizado =
      normalizarTexto(texto);

    if (!textoNormalizado) {
      setFormulario((anterior) => ({
        ...anterior,
        cliente_id: "",
      }));

      return;
    }

    const clienteExacto =
      clientes.find(
        (cliente) =>
          normalizarTexto(
            cliente.nombre_empresa
          ) === textoNormalizado
      );

    setFormulario((anterior) => ({
      ...anterior,
      cliente_id: clienteExacto
        ? String(clienteExacto.id)
        : "",
    }));
  }

  const clientesSugeridos =
    busquedaCliente.trim()
      ? clientes
          .filter((cliente) => {
            const nombre =
              normalizarTexto(
                cliente.nombre_empresa
              );

            const texto =
              normalizarTexto(
                busquedaCliente
              );

            return (
              nombre.startsWith(texto) ||
              nombre.includes(texto)
            );
          })
          .slice(0, 10)
      : clientes.slice(0, 10);

  async function guardarCotizacion(e) {
    e.preventDefault();

    try {
      setMensaje("");
      setError("");

      if (!formulario.cliente_id) {
        throw new Error(
          "Debes seleccionar un cliente de la lista."
        );
      }

      const datosEnviar = {
        cliente_id:
          Number(
            formulario.cliente_id
          ),

        numero_cotizacion:
          formulario.numero_cotizacion.trim() ||
          null,

        valor:
          Number(formulario.valor) || 0,

        estado:
          normalizarEstado(
            formulario.estado
          ) ||
          "Pendiente de aprobación",

        descripcion:
          formulario.descripcion.trim() ||
          null,

        fecha_cierre:
          formulario.fecha_cierre ||
          null,

        observaciones:
          formulario.observaciones.trim() ||
          null,
      };

      const url = cotizacionEditando
        ? `${API}/cotizaciones/${cotizacionEditando.id}`
        : `${API}/cotizaciones`;

      const metodo = cotizacionEditando
        ? "PUT"
        : "POST";

      const respuesta = await fetch(url, {
        method: metodo,

        headers: {
          "Content-Type":
            "application/json",
        },

        body: JSON.stringify(
          datosEnviar
        ),
      });

      const datos =
        await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(
          datos.detail ||
            "No se pudo guardar la cotización"
        );
      }

      const numeroGenerado =
        datos.numero_cotizacion ||
        datos.cotizacion
          ?.numero_cotizacion;

      setMensaje(
        cotizacionEditando
          ? "Cotización actualizada correctamente."
          : numeroGenerado
          ? `Cotización ${numeroGenerado} creada correctamente.`
          : "Cotización creada correctamente."
      );

      setMostrarFormulario(false);
      setCotizacionEditando(null);
      setBusquedaCliente("");

      await cargarDatos();
    } catch (err) {
      console.error(
        "ERROR GUARDANDO COTIZACIÓN:",
        err
      );

      setError(
        err?.message ||
          "No se pudo guardar la cotización."
      );
    }
  }

  async function eliminarCotizacion(id) {
    const confirmar =
      window.confirm(
        "¿Está seguro de que desea eliminar esta cotización?"
      );

    if (!confirmar) {
      return;
    }

    try {
      setMensaje("");
      setError("");

      const respuesta = await fetch(
        `${API}/cotizaciones/${id}`,
        {
          method: "DELETE",
        }
      );

      const datos =
        await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(
          datos.detail ||
            "No se pudo eliminar la cotización"
        );
      }

      setMensaje(
        "Cotización eliminada correctamente."
      );

      await cargarDatos();
    } catch (err) {
      console.error(
        "ERROR ELIMINANDO COTIZACIÓN:",
        err
      );

      setError(
        err?.message ||
          "No se pudo eliminar la cotización."
      );
    }
  }

  const textoBusqueda =
    normalizarTexto(busqueda);

  const cotizacionesFiltradas =
    cotizaciones.filter(
      (cotizacion) => {
        if (
          !cotizacion ||
          typeof cotizacion !==
            "object"
        ) {
          return false;
        }

        return (
          normalizarTexto(
            cotizacion.numero_cotizacion
          ).includes(
            textoBusqueda
          ) ||
          normalizarTexto(
            cotizacion.cliente
          ).includes(
            textoBusqueda
          ) ||
          normalizarTexto(
            cotizacion.estado
          ).includes(
            textoBusqueda
          )
        );
      }
    );

  const valorTotal =
    cotizacionesFiltradas.reduce(
      (total, cotizacion) =>
        total +
        Number(
          cotizacion.valor || 0
        ),
      0
    );

  const valorAprobado =
    cotizacionesFiltradas
      .filter(
        (cotizacion) =>
          normalizarEstado(
            cotizacion.estado
          ) === "Aprobada"
      )
      .reduce(
        (total, cotizacion) =>
          total +
          Number(
            cotizacion.valor || 0
          ),
        0
      );

  const valorPendiente =
    cotizacionesFiltradas
      .filter(
        (cotizacion) =>
          normalizarEstado(
            cotizacion.estado
          ) ===
          "Pendiente de aprobación"
      )
      .reduce(
        (total, cotizacion) =>
          total +
          Number(
            cotizacion.valor || 0
          ),
        0
      );

  return (
    <div className="cotizaciones-page">

      {/* =====================================================
          ENCABEZADO
      ===================================================== */}

      <div className="page-header cotizaciones-header">

        <div>

          <div className="page-kicker">
            COMERCIAL / VENTAS
          </div>

          <h1>Cotizaciones</h1>

          <p>
            Gestión de cotizaciones comerciales
          </p>

        </div>

        <button
          type="button"
          onClick={() =>
            nuevaCotizacion()
          }
          className="primary-button cotizaciones-primary-button"
        >
          + Nueva cotización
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

      <div className="cards-grid cotizaciones-cards">

        <Resumen
          titulo="Cotizaciones"
          valor={
            cotizacionesFiltradas.length
          }
          tipo="cyan"
        />

        <Resumen
          titulo="Valor total"
          valor={formatCurrency(
            valorTotal
          )}
          tipo="violet"
        />

        <Resumen
          titulo="Valor pendiente"
          valor={formatCurrency(
            valorPendiente
          )}
          tipo="gold"
        />

        <Resumen
          titulo="Valor aprobado"
          valor={formatCurrency(
            valorAprobado
          )}
          tipo="mint"
        />

      </div>

      {/* =====================================================
          BUSCADOR GENERAL
      ===================================================== */}

      <div className="panel-card cotizaciones-search-panel">

        <div className="table-toolbar">

          <div>

            <span className="panel-kicker">
              CONSULTA COMERCIAL
            </span>

            <h2>
              Buscar cotización
            </h2>

          </div>

          <div className="table-count">
            {
              cotizacionesFiltradas.length
            }{" "}
            registros
          </div>

        </div>

        <div className="search-container">

          <input
            type="text"
            placeholder="Buscar por número, cliente o estado..."
            value={busqueda}
            onChange={(e) =>
              setBusqueda(
                e.target.value
              )
            }
            className="search-input"
            autoComplete="off"
          />

        </div>

      </div>

      {/* =====================================================
          FORMULARIO
      ===================================================== */}

      {mostrarFormulario && (
        <div className="panel-card cotizacion-form-panel">

          <div className="panel-title">

            <div>

              <span className="panel-kicker">
                REGISTRO COMERCIAL
              </span>

              <h2>
                {cotizacionEditando
                  ? "Editar cotización"
                  : "Nueva cotización"}
              </h2>

            </div>

          </div>

          <form
            onSubmit={
              guardarCotizacion
            }
          >

            <div className="form-grid">

              {/* =========================================
                  CLIENTE
              ========================================= */}

              <div className="form-field cliente-buscador">

                <label>
                  Cliente
                </label>

                <div className="cliente-search-wrapper">

                  <input
                    type="text"
                    list="cotizacion-clientes-sugerencias"
                    placeholder="Escribe las primeras letras del cliente..."
                    value={
                      busquedaCliente
                    }
                    onChange={
                      manejarBusquedaCliente
                    }
                    autoComplete="off"
                    className="form-control"
                  />

                  <datalist id="cotizacion-clientes-sugerencias">

                    {clientesSugeridos.map(
                      (cliente) => (
                        <option
                          key={`${cliente.id}-${cliente.nombre_empresa}`}
                          value={
                            cliente.nombre_empresa ||
                            ""
                          }
                          label={`${cliente.nit || "Sin NIT"}${cliente.ciudad ? ` — ${cliente.ciudad}` : ""}`}
                        />
                      )
                    )}

                  </datalist>

                </div>

                {formulario.cliente_id && (
                  <small className="cliente-seleccionado">
                    ✓ Cliente seleccionado
                  </small>
                )}

              </div>

              {/* =========================================
                  NÚMERO
              ========================================= */}

              <div className="form-field">

                <label>
                  Número de cotización
                </label>

                <input
                  name="numero_cotizacion"
                  placeholder="Automático si lo dejas vacío"
                  value={
                    formulario.numero_cotizacion
                  }
                  onChange={
                    manejarCambio
                  }
                  className="form-control"
                />

                {!cotizacionEditando && (
                  <small>
                    Ejemplo generado:
                    COT-2026-0004
                  </small>
                )}

              </div>

              {/* =========================================
                  VALOR
              ========================================= */}

              <div className="form-field">

                <label>
                  Valor
                </label>

                <input
                  name="valor"
                  type="number"
                  min="0"
                  step="1"
                  placeholder="Valor"
                  value={
                    formulario.valor
                  }
                  onChange={
                    manejarCambio
                  }
                  className="form-control"
                />

              </div>

              {/* =========================================
                  ESTADO
              ========================================= */}

              <div className="form-field">

                <label>
                  Estado
                </label>

                <select
                  name="estado"
                  value={
                    formulario.estado
                  }
                  onChange={
                    manejarCambio
                  }
                  className="form-control"
                >

                  <option value="Pendiente de aprobación">
                    Pendiente de aprobación
                  </option>

                  <option value="Aprobada">
                    Aprobada
                  </option>

                  <option value="Perdida">
                    Perdida
                  </option>

                </select>

              </div>

              {/* =========================================
                  FECHA CIERRE
              ========================================= */}

              <div className="form-field">

                <label>
                  Fecha de cierre
                </label>

                <input
                  name="fecha_cierre"
                  type="date"
                  value={
                    formulario.fecha_cierre
                  }
                  onChange={
                    manejarCambio
                  }
                  className="form-control"
                />

              </div>

              {/* =========================================
                  DESCRIPCIÓN / OBSERVACIONES
              ========================================= */}

              <div className="form-full">

                <div className="form-field">

                  <label>
                    Descripción
                  </label>

                  <textarea
                    name="descripcion"
                    placeholder="Descripción"
                    value={
                      formulario.descripcion
                    }
                    onChange={
                      manejarCambio
                    }
                    rows="3"
                    className="form-control"
                  />

                </div>

                <div className="form-field">

                  <label>
                    Observaciones
                  </label>

                  <textarea
                    name="observaciones"
                    placeholder="Observaciones"
                    value={
                      formulario.observaciones
                    }
                    onChange={
                      manejarCambio
                    }
                    rows="3"
                    className="form-control"
                  />

                </div>

              </div>

            </div>

            {/* =========================================
                ACCIONES
            ========================================= */}

            <div className="form-actions">

              <button
                type="submit"
                className="primary-button"
              >
                {cotizacionEditando
                  ? "Actualizar"
                  : "Guardar"}
              </button>

              <button
                type="button"
                onClick={() => {
                  setMostrarFormulario(
                    false
                  );
                  setCotizacionEditando(
                    null
                  );
                  setBusquedaCliente(
                    ""
                  );
                  setMensaje("");
                  setError("");
                }}
                className="secondary-button"
              >
                Cancelar
              </button>

            </div>

          </form>

        </div>
      )}

      {/* =====================================================
          TABLA
      ===================================================== */}

      <div className="panel-card cotizaciones-table-panel">

        <div className="table-toolbar">

          <div>

            <span className="panel-kicker">
              CONTROL COMERCIAL
            </span>

            <h2>
              Cotizaciones registradas
            </h2>

          </div>

          <div className="table-count">
            {
              cotizacionesFiltradas.length
            }{" "}
            registros
          </div>

        </div>

        <div className="table-wrapper">

          <table className="data-table">

            <thead>

              <tr>
                <th>Número</th>
                <th>Cliente</th>
                <th>Valor</th>
                <th>Estado</th>
                <th>Fecha</th>
                <th>Acciones</th>
              </tr>

            </thead>

            <tbody>

              {cotizacionesFiltradas.map(
                (cotizacion) => (
                  <tr
                    key={cotizacion.id}
                    onClick={() =>
                      editarCotizacion(
                        cotizacion
                      )
                    }
                    style={{
                      cursor:
                        "pointer",
                    }}
                  >

                    <td>
                      <strong>
                        {
                          cotizacion.numero_cotizacion
                        }
                      </strong>
                    </td>

                    <td>
                      {
                        cotizacion.cliente ||
                        "-"
                      }
                    </td>

                    <td>
                      {formatCurrency(
                        cotizacion.valor
                      )}
                    </td>

                    <td>

                      <EstadoBadge
                        estado={
                          cotizacion.estado
                        }
                      />

                    </td>

                    <td>
                      {
                        cotizacion.fecha_cotizacion ||
                        "-"
                      }
                    </td>

                    <td>

                      <div className="action-buttons">

                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();

                            editarCotizacion(
                              cotizacion
                            );
                          }}
                          className="action-edit"
                        >
                          Editar
                        </button>

                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();

                            onNuevaVenta(
                              cotizacion
                            );
                          }}
                          className="action-view"
                        >
                          Nueva venta
                        </button>

                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();

                            onNuevaEntrega(
                              cotizacion
                            );
                          }}
                          className="action-view"
                        >
                          Nueva entrega
                        </button>

                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();

                            eliminarCotizacion(
                              cotizacion.id
                            );
                          }}
                          className="action-delete"
                        >
                          Eliminar
                        </button>

                      </div>

                    </td>

                  </tr>
                )
              )}

              {cotizacionesFiltradas.length ===
                0 && (
                <tr>

                  <td
                    colSpan="6"
                    className="empty-state"
                  >

                    <div className="empty-icon">
                      ◇
                    </div>

                    <strong>
                      No se encontraron
                      cotizaciones
                    </strong>

                    <span>
                      Intenta modificar el
                      criterio de búsqueda.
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

function Resumen({
  titulo,
  valor,
  tipo = "cyan",
}) {
  return (
    <div
      className={`metric-card cotizacion-metric ${tipo}`}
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

function EstadoBadge({ estado }) {
  let clase = "status-pending";

  const estadoNormalizado =
    normalizarEstado(estado);

  if (
    estadoNormalizado ===
    "Aprobada"
  ) {
    clase = "status-completed";
  }

  if (
    estadoNormalizado ===
    "Perdida"
  ) {
    clase = "status-cancelled";
  }

  return (
    <span
      className={`status-badge ${clase}`}
    >

      <span className="status-dot"></span>

      {estadoNormalizado ||
        "Pendiente de aprobación"}

    </span>
  );
}

function normalizarTexto(texto = "") {
  return String(texto ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}

function normalizarEstado(estado) {
  if (!estado) {
    return "";
  }

  if (
    estado ===
      "Pendiente de aprobaci¢n" ||
    estado ===
      "Pendiente de aprobaci¾n" ||
    estado ===
      "Pendiente de aprobacion" ||
    estado ===
      "Pendiente de aprobación"
  ) {
    return "Pendiente de aprobación";
  }

  return estado;
}

function formatCurrency(value) {
  return new Intl.NumberFormat(
    "es-CO",
    {
      style: "currency",
      currency: "COP",
      maximumFractionDigits: 0,
    }
  ).format(Number(value) || 0);
}

export default Cotizaciones;