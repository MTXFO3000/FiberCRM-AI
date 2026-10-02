import { useEffect, useState } from "react";

const API =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";

const estadoInicial = {
  cotizacion_id: "",
  numero_venta: "",
  valor: "",
  estado: "Pendiente",
  observaciones: "",
};

function Ventas({
  cotizacionParaNuevaVenta,
  limpiarCotizacionParaNuevaVenta,
  onNuevaEntrega,
}) {
  const [ventas, setVentas] = useState([]);
  const [cotizaciones, setCotizaciones] =
    useState([]);

  const [busqueda, setBusqueda] =
    useState("");

  const [busquedaCotizacion, setBusquedaCotizacion] =
    useState("");

  const [mostrarFormulario, setMostrarFormulario] =
    useState(false);

  const [editandoId, setEditandoId] =
    useState(null);

  const [formulario, setFormulario] =
    useState({
      ...estadoInicial,
    });

  const [mensaje, setMensaje] =
    useState("");

  const [error, setError] =
    useState("");

  useEffect(() => {
    cargarDatos();
  }, []);

  useEffect(() => {
    if (
      cotizacionParaNuevaVenta &&
      cotizaciones.length > 0
    ) {
      nuevaVenta(
        cotizacionParaNuevaVenta
      );

      if (limpiarCotizacionParaNuevaVenta) {
        limpiarCotizacionParaNuevaVenta();
      }
    }
  }, [
    cotizacionParaNuevaVenta,
    cotizaciones,
    limpiarCotizacionParaNuevaVenta,
  ]);

  async function cargarDatos() {
    try {
      setError("");

      const [
        respuestaVentas,
        respuestaCotizaciones,
      ] = await Promise.all([
        fetch(`${API}/ventas`),
        fetch(`${API}/cotizaciones`),
      ]);

      if (
        !respuestaVentas.ok ||
        !respuestaCotizaciones.ok
      ) {
        throw new Error(
          "No se pudieron cargar los datos"
        );
      }

      const datosVentas =
        await respuestaVentas.json();

      const datosCotizaciones =
        await respuestaCotizaciones.json();

      setVentas(
        Array.isArray(datosVentas)
          ? datosVentas.filter(
              (venta) =>
                venta &&
                typeof venta === "object"
            )
          : []
      );

      setCotizaciones(
        Array.isArray(datosCotizaciones)
          ? datosCotizaciones.filter(
              (cotizacion) =>
                cotizacion &&
                typeof cotizacion === "object"
            )
          : []
      );
    } catch (err) {
      console.error(
        "ERROR CARGANDO VENTAS:",
        err
      );

      setError(
        err?.message ||
          "No se pudieron cargar los datos."
      );
    }
  }

  function cambiarCampo(e) {
    const { name, value } = e.target;

    if (name === "cotizacion_id") {
      seleccionarCotizacion(value);
      return;
    }

    setFormulario((anterior) => ({
      ...anterior,
      [name]: value,
    }));
  }

  function seleccionarCotizacion(
    cotizacionId
  ) {
    const cotizacion =
      cotizaciones.find(
        (item) =>
          Number(item.id) ===
          Number(cotizacionId)
      );

    if (!cotizacion) {
      setFormulario((anterior) => ({
        ...anterior,
        cotizacion_id: "",
      }));

      setBusquedaCotizacion("");

      return;
    }

    setFormulario((anterior) => ({
      ...anterior,
      cotizacion_id: String(
        cotizacion.id
      ),
      valor:
        anterior.valor ||
        cotizacion.valor ||
        "",
    }));

    setBusquedaCotizacion(
      cotizacion.numero_cotizacion ||
        ""
    );
  }

  function manejarBusquedaCotizacion(e) {
    const texto = e.target.value;

    setBusquedaCotizacion(texto);

    const textoNormalizado =
      normalizarTexto(texto);

    if (!textoNormalizado) {
      setFormulario((anterior) => ({
        ...anterior,
        cotizacion_id: "",
      }));

      return;
    }

    const cotizacionExacta =
      cotizaciones.find((cotizacion) => {
        const numero =
          normalizarTexto(
            cotizacion.numero_cotizacion
          );

        const cliente =
          normalizarTexto(
            cotizacion.cliente
          );

        return (
          numero === textoNormalizado ||
          cliente === textoNormalizado
        );
      });

    if (cotizacionExacta) {
      setFormulario((anterior) => ({
        ...anterior,
        cotizacion_id:
          String(cotizacionExacta.id),
        valor:
          anterior.valor ||
          cotizacionExacta.valor ||
          "",
      }));
    } else {
      setFormulario((anterior) => ({
        ...anterior,
        cotizacion_id: "",
      }));
    }
  }

  function nuevaVenta(
    cotizacionInicial = null
  ) {
    setEditandoId(null);

    const cotizacionId =
      cotizacionInicial
        ? String(cotizacionInicial.id)
        : "";

    setFormulario({
      ...estadoInicial,

      cotizacion_id:
        cotizacionId,

      valor:
        cotizacionInicial
          ? cotizacionInicial.valor ||
            ""
          : "",
    });

    setBusquedaCotizacion(
      cotizacionInicial
        ? cotizacionInicial.numero_cotizacion ||
            ""
        : ""
    );

    setMensaje("");
    setError("");
    setMostrarFormulario(true);
  }

  function editarVenta(venta) {
    if (!venta) {
      return;
    }

    setEditandoId(venta.id);

    const cotizacion =
      cotizaciones.find(
        (item) =>
          Number(item.id) ===
          Number(
            venta.cotizacion_id
          )
      );

    setFormulario({
      cotizacion_id:
        venta.cotizacion_id
          ? String(
              venta.cotizacion_id
            )
          : "",

      numero_venta:
        venta.numero_venta || "",

      valor:
        venta.valor ?? "",

      estado:
        venta.estado ||
        "Pendiente",

      observaciones:
        venta.observaciones || "",
    });

    setBusquedaCotizacion(
      cotizacion
        ? cotizacion.numero_cotizacion ||
            ""
        : venta.numero_cotizacion ||
            ""
    );

    setMensaje("");
    setError("");
    setMostrarFormulario(true);
  }

  function cancelar() {
    setMostrarFormulario(false);
    setEditandoId(null);
    setBusquedaCotizacion("");

    setFormulario({
      ...estadoInicial,
    });
  }

  async function guardarVenta(e) {
    e.preventDefault();

    try {
      setMensaje("");
      setError("");

      if (!formulario.cotizacion_id) {
        throw new Error(
          "Debes seleccionar una cotización de la lista."
        );
      }

      const cotizacion =
        cotizaciones.find(
          (item) =>
            Number(item.id) ===
            Number(
              formulario.cotizacion_id
            )
        );

      if (!cotizacion) {
        throw new Error(
          "La cotización seleccionada no existe."
        );
      }

      const datos = {
        cotizacion_id:
          Number(
            formulario.cotizacion_id
          ),

        numero_venta:
          formulario.numero_venta.trim() ||
          null,

        valor:
          Number(formulario.valor) || 0,

        estado:
          formulario.estado ||
          "Pendiente",

        observaciones:
          formulario.observaciones.trim() ||
          null,
      };

      const url = editandoId
        ? `${API}/ventas/${editandoId}`
        : `${API}/ventas`;

      const metodo = editandoId
        ? "PUT"
        : "POST";

      const respuesta =
        await fetch(
          url,
          {
            method: metodo,

            headers: {
              "Content-Type":
                "application/json",
            },

            body: JSON.stringify(datos),
          }
        );

      const resultado =
        await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(
          resultado.detail ||
            "No se pudo guardar la venta"
        );
      }

      const numeroGenerado =
        resultado.numero_venta ||
        resultado.venta
          ?.numero_venta;

      setMensaje(
        editandoId
          ? "Venta actualizada correctamente."
          : numeroGenerado
          ? `Venta ${numeroGenerado} creada correctamente.`
          : "Venta creada correctamente."
      );

      setMostrarFormulario(false);
      setEditandoId(null);
      setBusquedaCotizacion("");

      setFormulario({
        ...estadoInicial,
      });

      await cargarDatos();
    } catch (err) {
      console.error(
        "ERROR GUARDANDO VENTA:",
        err
      );

      setError(
        err?.message ||
          "No se pudo guardar la venta."
      );
    }
  }

  async function eliminarVenta(id) {
    const confirmar =
      window.confirm(
        "¿Seguro que deseas eliminar esta venta?"
      );

    if (!confirmar) {
      return;
    }

    try {
      setMensaje("");
      setError("");

      const respuesta =
        await fetch(
          `${API}/ventas/${id}`,
          {
            method: "DELETE",
          }
        );

      const resultado =
        await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(
          resultado.detail ||
            "No se pudo eliminar la venta"
        );
      }

      setMensaje(
        "Venta eliminada correctamente."
      );

      await cargarDatos();
    } catch (err) {
      console.error(
        "ERROR ELIMINANDO VENTA:",
        err
      );

      setError(
        err?.message ||
          "No se pudo eliminar la venta."
      );
    }
  }

  const textoBusqueda =
    normalizarTexto(busqueda);

  const ventasFiltradas =
    ventas.filter((venta) => {
      const numeroVenta =
        normalizarTexto(
          venta.numero_venta
        );

      const cliente =
        normalizarTexto(
          venta.cliente
        );

      const numeroCotizacion =
        normalizarTexto(
          venta.numero_cotizacion
        );

      const estado =
        normalizarTexto(
          venta.estado
        );

      return (
        numeroVenta.includes(
          textoBusqueda
        ) ||
        cliente.includes(
          textoBusqueda
        ) ||
        numeroCotizacion.includes(
          textoBusqueda
        ) ||
        estado.includes(
          textoBusqueda
        )
      );
    });

  const totalVentas =
    ventas.length;

  const valorTotal =
    ventas.reduce(
      (total, venta) =>
        total +
        Number(
          venta.valor || 0
        ),
      0
    );

  const pendientes =
    ventas.filter(
      (venta) =>
        venta.estado ===
        "Pendiente"
    ).length;

  const completadas =
    ventas.filter(
      (venta) =>
        venta.estado ===
          "Completada" ||
        venta.estado ===
          "Realizada"
    ).length;

  const cotizacionesSugeridas =
    busquedaCotizacion.trim()
      ? cotizaciones
          .filter((cotizacion) => {
            const texto =
              normalizarTexto(
                busquedaCotizacion
              );

            const numero =
              normalizarTexto(
                cotizacion.numero_cotizacion
              );

            const cliente =
              normalizarTexto(
                cotizacion.cliente
              );

            return (
              numero.startsWith(texto) ||
              cliente.startsWith(texto) ||
              numero.includes(texto) ||
              cliente.includes(texto)
            );
          })
          .slice(0, 10)
      : cotizaciones.slice(0, 10);

  return (
    <div className="ventas-page">

      {/* =====================================================
          ENCABEZADO
      ===================================================== */}

      <div className="page-header ventas-header">

        <div>

          <div className="page-kicker">
            COMERCIAL / OPERACIONES
          </div>

          <h1>Ventas</h1>

          <p>
            Gestión y seguimiento de ventas
          </p>

        </div>

        <button
          type="button"
          onClick={() =>
            nuevaVenta()
          }
          className="primary-button ventas-primary-button"
        >
          + Nueva venta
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

      <div className="cards-grid ventas-cards">

        <Resumen
          titulo="Ventas"
          valor={totalVentas}
          tipo="cyan"
        />

        <Resumen
          titulo="Valor vendido"
          valor={formatCurrency(
            valorTotal
          )}
          tipo="violet"
        />

        <Resumen
          titulo="Pendientes"
          valor={pendientes}
          tipo="gold"
        />

        <Resumen
          titulo="Completadas"
          valor={completadas}
          tipo="mint"
        />

      </div>

      {/* =====================================================
          FORMULARIO
      ===================================================== */}

      {mostrarFormulario && (
        <div className="panel-card venta-form-panel">

          <div className="panel-title">

            <div>

              <span className="panel-kicker">
                REGISTRO COMERCIAL
              </span>

              <h2>
                {editandoId
                  ? "Editar venta"
                  : "Nueva venta"}
              </h2>

            </div>

          </div>

          <form
            onSubmit={guardarVenta}
          >

            <div className="form-grid">

              {/* =========================================
                  COTIZACIÓN
              ========================================= */}

              <div className="form-field">

                <label>
                  Cotización
                </label>

                <input
                  type="text"
                  list="ventas-cotizaciones-sugerencias"
                  placeholder="Escribe número de cotización o cliente..."
                  value={
                    busquedaCotizacion
                  }
                  onChange={
                    manejarBusquedaCotizacion
                  }
                  autoComplete="off"
                  className="form-control"
                  required={
                    !formulario.cotizacion_id
                  }
                />

                <datalist id="ventas-cotizaciones-sugerencias">

                  {cotizacionesSugeridas.map(
                    (cotizacion) => (
                      <option
                        key={`${cotizacion.id}-${cotizacion.numero_cotizacion}`}
                        value={
                          cotizacion.numero_cotizacion ||
                          ""
                        }
                        label={`${cotizacion.cliente || "Sin cliente"}${cotizacion.valor ? ` — ${formatCurrency(cotizacion.valor)}` : ""}`}
                      />
                    )
                  )}

                </datalist>

                {formulario.cotizacion_id && (
                  <small className="cliente-seleccionado">
                    ✓ Cotización seleccionada
                  </small>
                )}

              </div>

              {/* =========================================
                  NÚMERO DE VENTA
              ========================================= */}

              <div className="form-field">

                <label>
                  Número de venta
                </label>

                <input
                  name="numero_venta"
                  value={
                    formulario.numero_venta
                  }
                  onChange={
                    cambiarCampo
                  }
                  placeholder="Automático si lo dejas vacío"
                  className="form-control"
                />

                {!editandoId && (
                  <small>
                    Ejemplo generado:
                    V-2026-0004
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
                  type="number"
                  name="valor"
                  value={
                    formulario.valor
                  }
                  onChange={
                    cambiarCampo
                  }
                  min="0"
                  step="1"
                  className="form-control"
                />

                {formulario.cotizacion_id && (
                  <small>
                    Valor tomado de la
                    cotización seleccionada.
                  </small>
                )}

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
                    cambiarCampo
                  }
                  className="form-control"
                >

                  <option value="Pendiente">
                    Pendiente
                  </option>

                  <option value="En proceso">
                    En proceso
                  </option>

                  <option value="Completada">
                    Completada
                  </option>

                  <option value="Cancelada">
                    Cancelada
                  </option>

                </select>

              </div>

              {/* =========================================
                  OBSERVACIONES
              ========================================= */}

              <div className="form-full">

                <div className="form-field">

                  <label>
                    Observaciones
                  </label>

                  <textarea
                    name="observaciones"
                    value={
                      formulario.observaciones
                    }
                    onChange={
                      cambiarCampo
                    }
                    rows="3"
                    className="form-control"
                  />

                </div>

              </div>

            </div>

            <div className="form-actions">

              <button
                type="submit"
                className="primary-button"
              >
                {editandoId
                  ? "Actualizar venta"
                  : "Guardar venta"}
              </button>

              <button
                type="button"
                onClick={cancelar}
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

      <div className="panel-card ventas-table-panel">

        <div className="table-toolbar">

          <div>

            <span className="panel-kicker">
              CONTROL COMERCIAL
            </span>

            <h2>
              Ventas registradas
            </h2>

          </div>

          <div className="table-count">
            {
              ventasFiltradas.length
            }{" "}
            registros
          </div>

        </div>

        <div className="ventas-search-panel">

          <div className="search-container">

            <input
              type="text"
              placeholder="Buscar por venta, cliente, cotización o estado..."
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

        <div className="table-wrapper">

          <table className="data-table">

            <thead>

              <tr>
                <th>Venta</th>
                <th>Cliente</th>
                <th>Cotización</th>
                <th>Valor</th>
                <th>Estado</th>
                <th>Fecha</th>
                <th>Acciones</th>
              </tr>

            </thead>

            <tbody>

              {ventasFiltradas.map(
                (venta) => (
                  <tr key={venta.id}>

                    <td
                      onClick={() =>
                        editarVenta(
                          venta
                        )
                      }
                      style={{
                        cursor:
                          "pointer",
                      }}
                    >

                      <strong>
                        {
                          venta.numero_venta ||
                          `Venta #${venta.id}`
                        }
                      </strong>

                    </td>

                    <td>
                      {
                        venta.cliente ||
                        "-"
                      }
                    </td>

                    <td>
                      {
                        venta.numero_cotizacion ||
                        "-"
                      }
                    </td>

                    <td>
                      {formatCurrency(
                        venta.valor
                      )}
                    </td>

                    <td>

                      <EstadoBadge
                        estado={
                          venta.estado
                        }
                      />

                    </td>

                    <td>
                      {
                        venta.fecha_venta ||
                        "-"
                      }
                    </td>

                    <td>

                      <div className="action-buttons">

                        <button
                          type="button"
                          onClick={() =>
                            editarVenta(
                              venta
                            )
                          }
                          className="action-edit"
                        >
                          Editar
                        </button>

                        <button
                          type="button"
                          onClick={() => {
                            const cotizacion =
                              cotizaciones.find(
                                (item) =>
                                  Number(
                                    item.id
                                  ) ===
                                  Number(
                                    venta.cotizacion_id
                                  )
                              );

                            onNuevaEntrega({
                              ...(cotizacion ||
                                {}),
                              cliente_id:
                                venta.cliente_id ||
                                cotizacion?.cliente_id ||
                                "",
                              cotizacion_id:
                                venta.cotizacion_id ||
                                "",
                            });
                          }}
                          className="action-view"
                        >
                          Nueva entrega
                        </button>

                        <button
                          type="button"
                          onClick={() =>
                            eliminarVenta(
                              venta.id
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

              {ventasFiltradas.length ===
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
                      No se encontraron ventas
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
      className={`metric-card venta-metric ${tipo}`}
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

function EstadoBadge({
  estado,
}) {
  let clase =
    "status-pending";

  if (
    estado === "Completada" ||
    estado === "Realizada"
  ) {
    clase =
      "status-completed";
  }

  if (
    estado === "Cancelada"
  ) {
    clase =
      "status-cancelled";
  }

  if (
    estado === "En proceso"
  ) {
    clase =
      "status-process";
  }

  return (
    <span
      className={`status-badge ${clase}`}
    >

      <span className="status-dot"></span>

      {estado || "Pendiente"}

    </span>
  );
}

function normalizarTexto(
  texto = ""
) {
  return String(texto ?? "")
    .normalize("NFD")
    .replace(
      /[\u0300-\u036f]/g,
      ""
    )
    .toLowerCase()
    .trim();
}

function formatCurrency(value) {
  return new Intl.NumberFormat(
    "es-CO",
    {
      style: "currency",
      currency: "COP",
      maximumFractionDigits: 0,
    }
  ).format(
    Number(value) || 0
  );
}

export default Ventas;