import { useEffect, useState } from "react";

const API =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";

const estadoInicial = {
  cliente_id: "",
  cotizacion_id: "",
  fecha_entrega: "",
  estado: "Pendiente",
  descripcion: "",
  observaciones: "",
};

function Entregas({
  entregaInicial,
  limpiarEntregaInicial,
}) {
  const [entregas, setEntregas] = useState([]);
  const [clientes, setClientes] = useState([]);
  const [cotizaciones, setCotizaciones] = useState([]);

  const [busqueda, setBusqueda] = useState("");
  const [busquedaCliente, setBusquedaCliente] =
    useState("");

  const [mostrarFormulario, setMostrarFormulario] =
    useState(false);

  const [editandoId, setEditandoId] =
    useState(null);

  const [formulario, setFormulario] =
    useState({
      ...estadoInicial,
    });

  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    cargarDatos();
  }, []);

  useEffect(() => {
    if (
      entregaInicial &&
      clientes.length > 0 &&
      cotizaciones.length > 0
    ) {
      nuevaEntrega(entregaInicial);

      if (limpiarEntregaInicial) {
        limpiarEntregaInicial();
      }
    }
  }, [
    entregaInicial,
    clientes,
    cotizaciones,
    limpiarEntregaInicial,
  ]);

  async function cargarDatos() {
    try {
      setError("");

      const [
        respuestaEntregas,
        respuestaClientes,
        respuestaCotizaciones,
      ] = await Promise.all([
        fetch(`${API}/entregas`),
        fetch(`${API}/clientes`),
        fetch(`${API}/cotizaciones`),
      ]);

      if (
        !respuestaEntregas.ok ||
        !respuestaClientes.ok ||
        !respuestaCotizaciones.ok
      ) {
        throw new Error(
          "No se pudieron cargar los datos"
        );
      }

      const datosEntregas =
        await respuestaEntregas.json();

      const datosClientes =
        await respuestaClientes.json();

      const datosCotizaciones =
        await respuestaCotizaciones.json();

      setEntregas(
        Array.isArray(datosEntregas)
          ? datosEntregas.filter(
              (entrega) =>
                entrega &&
                typeof entrega ===
                  "object"
            )
          : []
      );

      setClientes(
        Array.isArray(datosClientes)
          ? datosClientes.filter(
              (cliente) =>
                cliente &&
                typeof cliente ===
                  "object"
            )
          : []
      );

      setCotizaciones(
        Array.isArray(
          datosCotizaciones
        )
          ? datosCotizaciones.filter(
              (cotizacion) =>
                cotizacion &&
                typeof cotizacion ===
                  "object"
            )
          : []
      );
    } catch (err) {
      console.error(
        "ERROR CARGANDO ENTREGAS:",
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

    setFormulario((anterior) => {
      const siguiente = {
        ...anterior,
        [name]: value,
      };

      if (name === "cliente_id") {
        const cotizacionActual =
          cotizaciones.find(
            (cotizacion) =>
              Number(cotizacion.id) ===
              Number(
                anterior.cotizacion_id
              )
          );

        if (
          cotizacionActual &&
          Number(
            cotizacionActual.cliente_id
          ) !== Number(value)
        ) {
          siguiente.cotizacion_id = "";
        }
      }

      return siguiente;
    });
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
        cotizacion_id: "",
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
      cotizacion_id:
        clienteExacto
          ? anterior.cotizacion_id
          : "",
    }));
  }

  function nuevaEntrega(
    datosIniciales = null
  ) {
    setEditandoId(null);

    const clienteInicial =
      datosIniciales?.cliente_id
        ? clientes.find(
            (cliente) =>
              Number(cliente.id) ===
              Number(
                datosIniciales.cliente_id
              )
          )
        : null;

    setFormulario({
      ...estadoInicial,

      cliente_id:
        datosIniciales?.cliente_id
          ? String(
              datosIniciales.cliente_id
            )
          : "",

      cotizacion_id:
        datosIniciales?.cotizacion_id
          ? String(
              datosIniciales.cotizacion_id
            )
          : "",

      fecha_entrega:
        datosIniciales?.fecha_entrega ||
        "",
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

  function editarEntrega(entrega) {
    if (!entrega) {
      return;
    }

    setEditandoId(entrega.id);

    setFormulario({
      cliente_id:
        entrega.cliente_id
          ? String(entrega.cliente_id)
          : "",

      cotizacion_id:
        entrega.cotizacion_id
          ? String(
              entrega.cotizacion_id
            )
          : "",

      fecha_entrega:
        entrega.fecha_entrega || "",

      estado:
        entrega.estado ||
        "Pendiente",

      descripcion:
        entrega.descripcion || "",

      observaciones:
        entrega.observaciones || "",
    });

    const clienteEncontrado =
      clientes.find(
        (cliente) =>
          Number(cliente.id) ===
          Number(
            entrega.cliente_id
          )
      );

    setBusquedaCliente(
      clienteEncontrado
        ? clienteEncontrado.nombre_empresa ||
            ""
        : entrega.cliente || ""
    );

    setMensaje("");
    setError("");
    setMostrarFormulario(true);
  }

  function cancelar() {
    setMostrarFormulario(false);
    setEditandoId(null);
    setBusquedaCliente("");

    setFormulario({
      ...estadoInicial,
    });
  }

  async function guardarEntrega(e) {
    e.preventDefault();

    try {
      setMensaje("");
      setError("");

      if (!formulario.cliente_id) {
        throw new Error(
          "Debes seleccionar un cliente de la lista."
        );
      }

      if (
        formulario.cotizacion_id
      ) {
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

        if (
          Number(
            cotizacion.cliente_id
          ) !==
          Number(
            formulario.cliente_id
          )
        ) {
          throw new Error(
            "La cotización seleccionada no pertenece al cliente."
          );
        }
      }

      const datos = {
        cliente_id: Number(
          formulario.cliente_id
        ),

        cotizacion_id:
          formulario.cotizacion_id
            ? Number(
                formulario.cotizacion_id
              )
            : null,

        fecha_entrega:
          formulario.fecha_entrega ||
          null,

        estado:
          formulario.estado ||
          "Pendiente",

        descripcion:
          formulario.descripcion.trim() ||
          null,

        observaciones:
          formulario.observaciones.trim() ||
          null,
      };

      const url = editandoId
        ? `${API}/entregas/${editandoId}`
        : `${API}/entregas`;

      const metodo = editandoId
        ? "PUT"
        : "POST";

      const respuesta = await fetch(
        url,
        {
          method: metodo,

          headers: {
            "Content-Type":
              "application/json",
          },

          body: JSON.stringify(
            datos
          ),
        }
      );

      const resultado =
        await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(
          resultado.detail ||
            "No se pudo guardar la entrega"
        );
      }

      setMensaje(
        editandoId
          ? "Entrega actualizada correctamente."
          : "Entrega creada correctamente."
      );

      setMostrarFormulario(false);
      setEditandoId(null);
      setBusquedaCliente("");

      setFormulario({
        ...estadoInicial,
      });

      await cargarDatos();
    } catch (err) {
      console.error(
        "ERROR GUARDANDO ENTREGA:",
        err
      );

      setError(
        err?.message ||
          "No se pudo guardar la entrega."
      );
    }
  }

  async function eliminarEntrega(id) {
    const confirmar =
      window.confirm(
        "¿Seguro que deseas eliminar esta entrega?"
      );

    if (!confirmar) {
      return;
    }

    try {
      setMensaje("");
      setError("");

      const respuesta =
        await fetch(
          `${API}/entregas/${id}`,
          {
            method: "DELETE",
          }
        );

      const resultado =
        await respuesta.json();

      if (!respuesta.ok) {
        throw new Error(
          resultado.detail ||
            "No se pudo eliminar la entrega"
        );
      }

      setMensaje(
        "Entrega eliminada correctamente."
      );

      await cargarDatos();
    } catch (err) {
      console.error(
        "ERROR ELIMINANDO ENTREGA:",
        err
      );

      setError(
        err?.message ||
          "No se pudo eliminar la entrega."
      );
    }
  }

  const textoBusqueda =
    normalizarTexto(busqueda);

  const entregasFiltradas =
    entregas.filter((entrega) => {
      const cliente =
        normalizarTexto(
          entrega.cliente
        );

      const numeroCotizacion =
        normalizarTexto(
          entrega.numero_cotizacion
        );

      const estado =
        normalizarTexto(
          entrega.estado
        );

      const descripcion =
        normalizarTexto(
          entrega.descripcion
        );

      return (
        cliente.includes(
          textoBusqueda
        ) ||
        numeroCotizacion.includes(
          textoBusqueda
        ) ||
        estado.includes(
          textoBusqueda
        ) ||
        descripcion.includes(
          textoBusqueda
        )
      );
    });

  const totalEntregas =
    entregas.length;

  const pendientes =
    entregas.filter(
      (entrega) =>
        entrega.estado ===
        "Pendiente"
    ).length;

  const realizadas =
    entregas.filter(
      (entrega) =>
        entrega.estado ===
          "Realizada" ||
        entrega.estado ===
          "Completada"
    ).length;

  const cotizacionesDisponibles =
    formulario.cliente_id
      ? cotizaciones.filter(
          (cotizacion) =>
            Number(
              cotizacion.cliente_id
            ) ===
            Number(
              formulario.cliente_id
            )
        )
      : [];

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
              nombre.startsWith(
                texto
              ) ||
              nombre.includes(texto)
            );
          })
          .slice(0, 10)
      : clientes.slice(0, 10);

  return (
    <div className="entregas-page">

      {/* =====================================================
          ENCABEZADO
      ===================================================== */}

      <div className="page-header entregas-header">

        <div>

          <div className="page-kicker">
            LOGÍSTICA / OPERACIONES
          </div>

          <h1>Entregas</h1>

          <p>
            Gestión y seguimiento de entregas
          </p>

        </div>

        <button
          type="button"
          className="primary-button entrega-primary-button"
          onClick={() =>
            nuevaEntrega()
          }
        >
          + Nueva entrega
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

      <div className="cards-grid entregas-cards">

        <Card
          titulo="Entregas"
          valor={totalEntregas}
          tipo="cyan"
        />

        <Card
          titulo="Pendientes"
          valor={pendientes}
          tipo="gold"
        />

        <Card
          titulo="Realizadas"
          valor={realizadas}
          tipo="mint"
        />

        <Card
          titulo="Por gestionar"
          valor={Math.max(
            totalEntregas -
              realizadas,
            0
          )}
          tipo="violet"
        />

      </div>

      {/* =====================================================
          FORMULARIO
      ===================================================== */}

      {mostrarFormulario && (
        <div className="panel-card entrega-form-panel">

          <div className="panel-title">

            <div>

              <span className="panel-kicker">
                REGISTRO DE ENTREGA
              </span>

              <h2>
                {editandoId
                  ? "Editar entrega"
                  : "Nueva entrega"}
              </h2>

            </div>

          </div>

          <form
            onSubmit={
              guardarEntrega
            }
          >

            <div className="form-grid">

              {/* =========================================
                  CLIENTE
              ========================================= */}

              <Campo label="Cliente">

                <input
                  type="text"
                  list="entregas-clientes-sugerencias"
                  placeholder="Escribe las primeras letras del cliente..."
                  value={
                    busquedaCliente
                  }
                  onChange={
                    manejarBusquedaCliente
                  }
                  autoComplete="off"
                  className="form-control"
                  required={!formulario.cliente_id}
                />

                <datalist id="entregas-clientes-sugerencias">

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

                {formulario.cliente_id && (
                  <small className="cliente-seleccionado">
                    ✓ Cliente seleccionado
                  </small>
                )}

              </Campo>

              {/* =========================================
                  COTIZACIÓN
              ========================================= */}

              <Campo label="Cotización">

                <select
                  name="cotizacion_id"
                  value={
                    formulario.cotizacion_id
                  }
                  onChange={
                    cambiarCampo
                  }
                  className="form-control"
                >

                  <option value="">
                    Sin cotización asociada
                  </option>

                  {cotizacionesDisponibles.map(
                    (cotizacion) => (
                      <option
                        key={
                          cotizacion.id
                        }
                        value={
                          cotizacion.id
                        }
                      >
                        {
                          cotizacion.numero_cotizacion ||
                          `Cotización #${cotizacion.id}`
                        }{" "}
                        -{" "}
                        {
                          cotizacion.cliente ||
                          ""
                        }
                      </option>
                    )
                  )}

                </select>

                {formulario.cliente_id &&
                  cotizacionesDisponibles.length ===
                    0 && (
                    <small>
                      Este cliente no tiene
                      cotizaciones asociadas.
                    </small>
                  )}

              </Campo>

              {/* =========================================
                  FECHA
              ========================================= */}

              <Campo label="Fecha de entrega">

                <input
                  type="date"
                  name="fecha_entrega"
                  value={
                    formulario.fecha_entrega
                  }
                  onChange={
                    cambiarCampo
                  }
                  className="form-control"
                />

              </Campo>

              {/* =========================================
                  ESTADO
              ========================================= */}

              <Campo label="Estado">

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

                  <option value="Realizada">
                    Realizada
                  </option>

                  <option value="Cancelada">
                    Cancelada
                  </option>

                </select>

              </Campo>

              {/* =========================================
                  DESCRIPCIÓN
              ========================================= */}

              <Campo label="Descripción">

                <input
                  name="descripcion"
                  value={
                    formulario.descripcion
                  }
                  onChange={
                    cambiarCampo
                  }
                  placeholder="Descripción de la entrega"
                  className="form-control"
                />

              </Campo>

              {/* =========================================
                  OBSERVACIONES
              ========================================= */}

              <div className="form-full">

                <Campo label="Observaciones">

                  <textarea
                    name="observaciones"
                    value={
                      formulario.observaciones
                    }
                    onChange={
                      cambiarCampo
                    }
                    rows="3"
                    placeholder="Observaciones adicionales..."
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
                {editandoId
                  ? "Actualizar entrega"
                  : "Guardar entrega"}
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

      <div className="panel-card entregas-table-panel">

        <div className="table-toolbar">

          <div>

            <span className="panel-kicker">
              CONTROL DE ENTREGAS
            </span>

            <h2>
              Listado de entregas
            </h2>

          </div>

          <div className="table-count">
            {
              entregasFiltradas.length
            }{" "}
            registros
          </div>

        </div>

        <div className="search-container">

          <input
            type="text"
            placeholder="Buscar por cliente, cotización, estado o descripción..."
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

        <div className="table-wrapper">

          <table className="data-table">

            <thead>

              <tr>
                <th>Cliente</th>
                <th>Cotización</th>
                <th>Fecha</th>
                <th>Estado</th>
                <th>Descripción</th>
                <th>Acciones</th>
              </tr>

            </thead>

            <tbody>

              {entregasFiltradas.map(
                (entrega) => (
                  <tr key={entrega.id}>

                    <td
                      onClick={() =>
                        editarEntrega(
                          entrega
                        )
                      }
                      style={{
                        cursor:
                          "pointer",
                      }}
                    >

                      <strong>
                        {
                          entrega.cliente ||
                          "-"
                        }
                      </strong>

                    </td>

                    <td>
                      {
                        entrega.numero_cotizacion ||
                        "-"
                      }
                    </td>

                    <td>
                      {
                        entrega.fecha_entrega ||
                        "-"
                      }
                    </td>

                    <td>

                      <EstadoBadge
                        estado={
                          entrega.estado
                        }
                      />

                    </td>

                    <td>
                      {
                        entrega.descripcion ||
                        "-"
                      }
                    </td>

                    <td>

                      <div className="action-buttons">

                        <button
                          type="button"
                          onClick={() =>
                            editarEntrega(
                              entrega
                            )
                          }
                          className="action-edit"
                        >
                          Editar
                        </button>

                        <button
                          type="button"
                          onClick={() =>
                            eliminarEntrega(
                              entrega.id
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

              {entregasFiltradas.length ===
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
                      No se encontraron entregas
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

function Campo({
  label,
  children,
}) {
  return (
    <div className="form-field">

      <label>
        {label}
      </label>

      {children}

    </div>
  );
}

function Card({
  titulo,
  valor,
  tipo = "cyan",
}) {
  return (
    <div
      className={`metric-card entrega-metric ${tipo}`}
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
    estado === "Realizada" ||
    estado === "Completada"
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

function normalizarTexto(texto = "") {
  return String(texto ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim();
}

export default Entregas;