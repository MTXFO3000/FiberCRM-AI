import { useEffect, useState } from "react";

import Clientes from "./pages/Clientes";
import Cotizaciones from "./pages/Cotizaciones";
import Ventas from "./pages/Ventas";
import Entregas from "./pages/Entregas";
import IA from "./pages/IA";

import "./index.css";

const API =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";

/* =========================================================
   UTILIDADES
========================================================= */

function normalizarEstado(estado) {
  if (!estado) {
    return "";
  }

  if (
    estado === "Pendiente de aprobaci¢n" ||
    estado === "Pendiente de aprobaci¾n" ||
    estado === "Pendiente de aprobacion" ||
    estado === "Pendiente de aprobación"
  ) {
    return "Pendiente de aprobación";
  }

  return estado;
}

function formatCurrency(valor) {
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
  }).format(Number(valor) || 0);
}

function agruparPorEstado(items = []) {
  if (!Array.isArray(items)) {
    return [];
  }

  const grupos = new Map();

  items.forEach((item) => {
    if (!item) {
      return;
    }

    const estado =
      normalizarEstado(item.estado) ||
      "Sin estado";

    const cantidad =
      Number(item.cantidad) || 0;

    const valor =
      Number(item.valor) || 0;

    if (!grupos.has(estado)) {
      grupos.set(estado, {
        estado,
        cantidad: 0,
        valor: 0,
      });
    }

    const actual = grupos.get(estado);

    actual.cantidad += cantidad;
    actual.valor += valor;
  });

  return Array.from(grupos.values());
}

/* =========================================================
   APP
========================================================= */

function App() {
  const [vista, setVista] =
    useState("dashboard");

  const [dashboard, setDashboard] =
    useState(null);

  const [cotizacionParaEditar, setCotizacionParaEditar] =
    useState(null);

  const [
    clienteParaNuevaCotizacion,
    setClienteParaNuevaCotizacion,
  ] = useState(null);

  const [
    cotizacionParaNuevaVenta,
    setCotizacionParaNuevaVenta,
  ] = useState(null);

  const [entregaInicial, setEntregaInicial] =
    useState(null);

  const [cargando, setCargando] =
    useState(true);

  const [error, setError] =
    useState("");

  /* =======================================================
     DASHBOARD
  ======================================================= */

  async function cargarDashboard() {
    try {
      setCargando(true);
      setError("");

      const response = await fetch(
        `${API}/dashboard`
      );

      if (!response.ok) {
        throw new Error(
          `Error ${response.status}: no se pudo obtener el dashboard`
        );
      }

      const data =
        await response.json();

      if (!data || typeof data !== "object") {
        throw new Error(
          "La respuesta del dashboard no es válida."
        );
      }

      setDashboard(data);
    } catch (err) {
      console.error(
        "ERROR CARGANDO DASHBOARD:",
        err
      );

      setError(
        err?.message ||
          "No se pudo conectar con el servidor."
      );
    } finally {
      setCargando(false);
    }
  }

  useEffect(() => {
    if (vista === "dashboard") {
      cargarDashboard();
    }
  }, [vista]);

  /* =======================================================
     NAVEGACIÓN
  ======================================================= */

  function cambiarVista(nombre) {
    setError("");
    setVista(nombre);
  }

  /* =======================================================
     FLUJOS ENTRE MÓDULOS
  ======================================================= */

  function editarCotizacionDesdeCliente(
    cotizacion
  ) {
    setCotizacionParaEditar(
      cotizacion
    );

    setClienteParaNuevaCotizacion(
      null
    );

    setCotizacionParaNuevaVenta(
      null
    );

    setEntregaInicial(null);

    setVista("cotizaciones");
  }

  function nuevaCotizacionDesdeCliente(
    cliente
  ) {
    setClienteParaNuevaCotizacion(
      cliente
    );

    setCotizacionParaEditar(null);
    setCotizacionParaNuevaVenta(null);
    setEntregaInicial(null);

    setVista("cotizaciones");
  }

  function nuevaVentaDesdeCotizacion(
    cotizacion
  ) {
    setCotizacionParaNuevaVenta(
      cotizacion
    );

    setCotizacionParaEditar(null);
    setClienteParaNuevaCotizacion(
      null
    );

    setEntregaInicial(null);

    setVista("ventas");
  }

  function nuevaEntregaDesdeCotizacion(
    cotizacion
  ) {
    setEntregaInicial({
      cliente_id:
        cotizacion?.cliente_id || "",

      cotizacion_id:
        cotizacion?.id || "",
    });

    setCotizacionParaNuevaVenta(
      null
    );

    setCotizacionParaEditar(null);

    setClienteParaNuevaCotizacion(
      null
    );

    setVista("entregas");
  }

  function nuevaEntregaDesdeCliente(
    cliente
  ) {
    setEntregaInicial({
      cliente_id:
        cliente?.id || "",

      cotizacion_id: "",
    });

    setCotizacionParaNuevaVenta(
      null
    );

    setCotizacionParaEditar(null);

    setClienteParaNuevaCotizacion(
      null
    );

    setVista("entregas");
  }

  function nuevaEntregaDesdeVenta(
    venta
  ) {
    const clienteId =
      venta?.cliente_id ||
      venta?.cliente?.id ||
      "";

    const cotizacionId =
      venta?.cotizacion_id ||
      "";

    setEntregaInicial({
      cliente_id: clienteId,
      cotizacion_id: cotizacionId,
    });

    setCotizacionParaNuevaVenta(
      null
    );

    setCotizacionParaEditar(null);

    setClienteParaNuevaCotizacion(
      null
    );

    setVista("entregas");
  }

  /* =======================================================
     CONTENIDO PRINCIPAL
  ======================================================= */

  function contenidoPrincipal() {
    /* =====================================================
       CLIENTES
    ===================================================== */

    if (vista === "clientes") {
      return (
        <Clientes
          onEditarCotizacion={
            editarCotizacionDesdeCliente
          }
          onNuevaCotizacion={
            nuevaCotizacionDesdeCliente
          }
          onNuevaEntrega={
            nuevaEntregaDesdeCliente
          }
        />
      );
    }

    /* =====================================================
       COTIZACIONES
    ===================================================== */

    if (vista === "cotizaciones") {
      return (
        <Cotizaciones
          cotizacionParaEditar={
            cotizacionParaEditar
          }
          limpiarCotizacionParaEditar={() =>
            setCotizacionParaEditar(
              null
            )
          }
          clienteParaNuevaCotizacion={
            clienteParaNuevaCotizacion
          }
          limpiarClienteParaNuevaCotizacion={() =>
            setClienteParaNuevaCotizacion(
              null
            )
          }
          onNuevaVenta={
            nuevaVentaDesdeCotizacion
          }
          onNuevaEntrega={
            nuevaEntregaDesdeCotizacion
          }
        />
      );
    }

    /* =====================================================
       VENTAS
    ===================================================== */

    if (vista === "ventas") {
      return (
        <Ventas
          cotizacionParaNuevaVenta={
            cotizacionParaNuevaVenta
          }
          limpiarCotizacionParaNuevaVenta={() =>
            setCotizacionParaNuevaVenta(
              null
            )
          }
          onNuevaEntrega={
            nuevaEntregaDesdeVenta
          }
        />
      );
    }

    /* =====================================================
       ENTREGAS
    ===================================================== */

    if (vista === "entregas") {
      return (
        <Entregas
          entregaInicial={
            entregaInicial
          }
          limpiarEntregaInicial={() =>
            setEntregaInicial(null)
          }
        />
      );
    }

    /* =====================================================
       ZORA
    ===================================================== */

    if (vista === "ia") {
      return <IA />;
    }

    /* =====================================================
       DASHBOARD
    ===================================================== */

    const cotizacionesPorEstado =
      agruparPorEstado(
        dashboard?.cotizaciones
          ?.por_estado
      );

    const ventasPorEstado =
      agruparPorEstado(
        dashboard?.ventas?.por_estado
      );

    const entregasPorEstado =
      agruparPorEstado(
        dashboard?.entregas
          ?.por_estado
      );

    return (
      <>
        <div className="topbar">

          <div>

            <h1>
              Resumen comercial
            </h1>

            <p>
              Vista general de FiberCRM AI
            </p>

          </div>

          <button
            type="button"
            className="refresh-button"
            onClick={
              cargarDashboard
            }
          >
            🔄 Actualizar
          </button>

        </div>

        {cargando && (
          <div className="loading-indicator">
            Actualizando información
            comercial...
          </div>
        )}

        {error && (
          <div className="error-box">
            {error}
          </div>
        )}

        {!cargando &&
          !dashboard &&
          !error && (
            <div className="empty-state">
              <div className="empty-icon">
                ◇
              </div>

              <strong>
                No hay información disponible
              </strong>

              <span>
                No fue posible cargar los
                indicadores del dashboard.
              </span>
            </div>
          )}

        {dashboard && (
          <>
            {/* =========================================
                MÉTRICAS PRINCIPALES
            ========================================= */}

            <div className="cards-grid">

              <div className="metric-card">

                <span>
                  Clientes
                </span>

                <strong>
                  {
                    dashboard.clientes
                      ?.total || 0
                  }
                </strong>

              </div>

              <div className="metric-card">

                <span>
                  Cotizaciones
                </span>

                <strong>
                  {
                    dashboard.cotizaciones
                      ?.total || 0
                  }
                </strong>

              </div>

              <div className="metric-card">

                <span>
                  Valor cotizado
                </span>

                <strong>
                  {formatCurrency(
                    dashboard.cotizaciones
                      ?.valor_total
                  )}
                </strong>

              </div>

              <div className="metric-card">

                <span>
                  Ventas
                </span>

                <strong>
                  {
                    dashboard.ventas
                      ?.total || 0
                  }
                </strong>

              </div>

              <div className="metric-card">

                <span>
                  Valor pendiente
                </span>

                <strong>
                  {formatCurrency(
                    dashboard.pipeline
                      ?.valor_pendiente
                  )}
                </strong>

              </div>

              <div className="metric-card">

                <span>
                  Valor aprobado
                </span>

                <strong>
                  {formatCurrency(
                    dashboard.pipeline
                      ?.valor_aprobado
                  )}
                </strong>

              </div>

              <div className="metric-card">

                <span>
                  Entregas pendientes
                </span>

                <strong>
                  {
                    dashboard.entregas
                      ?.pendientes || 0
                  }
                </strong>

              </div>

              <div className="metric-card">

                <span>
                  Conversión
                </span>

                <strong>
                  {
                    dashboard.indicadores
                      ?.porcentaje_conversion ??
                    0
                  }
                  %
                </strong>

              </div>

            </div>

            {/* =========================================
                RESUMEN
            ========================================= */}

            <div className="dashboard-grid">

              <section className="panel-card">

                <h2>
                  Resumen comercial
                </h2>

                <div className="summary-row">

                  <span>
                    Cotizaciones pendientes
                  </span>

                  <strong>
                    {
                      dashboard
                        .cotizaciones
                        ?.pendientes || 0
                    }
                  </strong>

                </div>

                <div className="summary-row">

                  <span>
                    Cotizaciones aprobadas
                  </span>

                  <strong>
                    {
                      dashboard
                        .cotizaciones
                        ?.aprobadas || 0
                    }
                  </strong>

                </div>

                <div className="summary-row">

                  <span>
                    Ventas
                  </span>

                  <strong>
                    {formatCurrency(
                      dashboard.ventas
                        ?.valor_total
                    )}
                  </strong>

                </div>

                <div className="summary-row">

                  <span>
                    Cotizaciones convertidas
                  </span>

                  <strong>
                    {
                      dashboard
                        .indicadores
                        ?.cotizaciones_convertidas ??
                      0
                    }{" "}
                    de{" "}
                    {
                      dashboard
                        .indicadores
                        ?.cotizaciones_totales ??
                      dashboard
                        .cotizaciones
                        ?.total ??
                      0
                    }
                  </strong>

                </div>

              </section>

              {/* =======================================
                  COTIZACIONES POR ESTADO
              ======================================= */}

              <section className="panel-card">

                <h2>
                  Cotizaciones por estado
                </h2>

                {cotizacionesPorEstado
                  .length > 0 ? (
                  cotizacionesPorEstado.map(
                    (item) => (
                      <div
                        className="list-row"
                        key={item.estado}
                      >

                        <div>

                          <strong>
                            {item.estado}
                          </strong>

                          <span>
                            {item.cantidad}{" "}
                            cotización
                            {item.cantidad !==
                            1
                              ? "es"
                              : ""}
                          </span>

                        </div>

                        <strong>
                          {formatCurrency(
                            item.valor
                          )}
                        </strong>

                      </div>
                    )
                  )
                ) : (
                  <div className="empty-state">
                    <span>
                      No hay datos por estado.
                    </span>
                  </div>
                )}

              </section>

              {/* =======================================
                  VENTAS POR ESTADO
              ======================================= */}

              <section className="panel-card">

                <h2>
                  Ventas por estado
                </h2>

                {ventasPorEstado
                  .length > 0 ? (
                  ventasPorEstado.map(
                    (item) => (
                      <div
                        className="list-row"
                        key={item.estado}
                      >

                        <div>

                          <strong>
                            {
                              item.estado ||
                              "Sin estado"
                            }
                          </strong>

                          <span>
                            {item.cantidad}{" "}
                            venta
                            {item.cantidad !==
                            1
                              ? "s"
                              : ""}
                          </span>

                        </div>

                        <strong>
                          {formatCurrency(
                            item.valor
                          )}
                        </strong>

                      </div>
                    )
                  )
                ) : (
                  <div className="empty-state">
                    <span>
                      No hay datos por estado.
                    </span>
                  </div>
                )}

              </section>

              {/* =======================================
                  ENTREGAS POR ESTADO
              ======================================= */}

              <section className="panel-card">

                <h2>
                  Entregas por estado
                </h2>

                {entregasPorEstado
                  .length > 0 ? (
                  entregasPorEstado.map(
                    (item) => (
                      <div
                        className="list-row"
                        key={item.estado}
                      >

                        <div>

                          <strong>
                            {item.estado}
                          </strong>

                          <span>
                            {item.cantidad}{" "}
                            entrega
                            {item.cantidad !==
                            1
                              ? "s"
                              : ""}
                          </span>

                        </div>

                      </div>
                    )
                  )
                ) : (
                  <div className="empty-state">
                    <span>
                      No hay datos por estado.
                    </span>
                  </div>
                )}

              </section>

              {/* =======================================
                  VENTAS POR MES
              ======================================= */}

              <section className="panel-card full-width">

                <h2>
                  Ventas por mes
                </h2>

                {Array.isArray(
                  dashboard.ventas
                    ?.por_mes
                ) &&
                dashboard.ventas.por_mes
                  .length > 0 ? (
                  dashboard.ventas.por_mes.map(
                    (item) => (
                      <div
                        className="list-row"
                        key={item.mes}
                      >

                        <div>

                          <strong>
                            {item.mes}
                          </strong>

                          <span>
                            {item.cantidad}{" "}
                            venta
                            {item.cantidad !==
                            1
                              ? "s"
                              : ""}
                          </span>

                        </div>

                        <strong>
                          {formatCurrency(
                            item.valor
                          )}
                        </strong>

                      </div>
                    )
                  )
                ) : (
                  <div className="empty-state">
                    <span>
                      No hay ventas registradas
                      por mes.
                    </span>
                  </div>
                )}

              </section>

            </div>
          </>
        )}
      </>
    );
  }

  /* =======================================================
     RENDER GENERAL
  ======================================================= */

  return (
    <div className="app-layout">

      {/* =====================================================
          SIDEBAR
      ===================================================== */}

      <aside className="sidebar">

        <div className="brand">

          <div className="brand-icon">
            F
          </div>

          <div>

            <strong>
              FiberCRM
            </strong>

            <span>
              AI
            </span>

          </div>

        </div>

        <div className="menu-title">
          PRINCIPAL
        </div>

        <nav>

          <button
            type="button"
            className={
              vista === "dashboard"
                ? "menu-item active"
                : "menu-item"
            }
            onClick={() =>
              cambiarVista(
                "dashboard"
              )
            }
          >
            <span>📊</span>
            Dashboard
          </button>

          <button
            type="button"
            className={
              vista === "clientes"
                ? "menu-item active"
                : "menu-item"
            }
            onClick={() =>
              cambiarVista(
                "clientes"
              )
            }
          >
            <span>👥</span>
            Clientes
          </button>

          <button
            type="button"
            className={
              vista ===
              "cotizaciones"
                ? "menu-item active"
                : "menu-item"
            }
            onClick={() =>
              cambiarVista(
                "cotizaciones"
              )
            }
          >
            <span>📄</span>
            Cotizaciones
          </button>

          <button
            type="button"
            className={
              vista === "ventas"
                ? "menu-item active"
                : "menu-item"
            }
            onClick={() =>
              cambiarVista(
                "ventas"
              )
            }
          >
            <span>💰</span>
            Ventas
          </button>

          <button
            type="button"
            className={
              vista === "entregas"
                ? "menu-item active"
                : "menu-item"
            }
            onClick={() =>
              cambiarVista(
                "entregas"
              )
            }
          >
            <span>🚚</span>
            Entregas
          </button>

          <button
            type="button"
            className={
              vista === "ia"
                ? "menu-item active"
                : "menu-item"
            }
            onClick={() =>
              cambiarVista("ia")
            }
          >
            <span>🤖</span>
            ZORA
          </button>

        </nav>

        <div className="sidebar-bottom">

          <div className="ai-box">

            <span>
              🤖
            </span>

            <div>

              <strong>
                FiberCRM AI
              </strong>

              <small>
                Inteligencia comercial
              </small>

            </div>

          </div>

        </div>

      </aside>

      {/* =====================================================
          CONTENIDO
      ===================================================== */}

      <main className="main-content">
        {contenidoPrincipal()}
      </main>

    </div>
  );
}

export default App;