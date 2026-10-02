import { useState, useRef, useEffect, useCallback } from "react";

const API = "http://127.0.0.1:8000";

function IA() {
  const [consulta, setConsulta] = useState("");
  const [respuesta, setRespuesta] = useState("");
  const [escuchando, setEscuchando] = useState(false);
  const [procesando, setProcesando] = useState(false);

  const [vozSeleccionada, setVozSeleccionada] =
    useState("helena");

  const [vocesDisponibles, setVocesDisponibles] =
    useState([]);

  const [historial, setHistorial] = useState([]);

  const reconocimientoRef = useRef(null);
  const temporizadorConsultaRef = useRef(null);

  // ============================================================
  // VOCES DISPONIBLES
  // ============================================================

  useEffect(() => {
    function cargarVoces() {
      if (!("speechSynthesis" in window)) {
        return;
      }

      const voces =
        window.speechSynthesis.getVoices();

      const vocesEspanol = voces.filter((voz) =>
        voz.lang.toLowerCase().startsWith("es")
      );

      setVocesDisponibles(vocesEspanol);
    }

    cargarVoces();

    if ("speechSynthesis" in window) {
      window.speechSynthesis.onvoiceschanged =
        cargarVoces;
    }

    return () => {
      if ("speechSynthesis" in window) {
        window.speechSynthesis.onvoiceschanged = null;
      }
    };
  }, []);

  // ============================================================
  // BUSCAR VOZ
  // ============================================================

  function buscarVozFemenina(tipo) {
    if (!vocesDisponibles.length) {
      return null;
    }

    const mapaVoces = {
      helena:
        "Microsoft Helena - Spanish (Spain)",

      laura:
        "Microsoft Laura - Spanish (Spain)",

      sabina:
        "Microsoft Sabina - Spanish (Mexico)",

      "google-es":
        "Google español",

      "google-us":
        "Google español de Estados Unidos",
    };

    const nombreBuscado = mapaVoces[tipo];

    return (
      vocesDisponibles.find(
        (voz) =>
          voz.name === nombreBuscado
      ) || null
    );
  }

  // ============================================================
  // HABLAR
  // ============================================================

  function hablar(texto) {
    if (!("speechSynthesis" in window)) {
      return;
    }

    if (!texto) {
      return;
    }

    window.speechSynthesis.cancel();

    const voz =
      new SpeechSynthesisUtterance(texto);

    const vozReal =
      buscarVozFemenina(vozSeleccionada);

    if (vozReal) {
      voz.voice = vozReal;
      voz.lang = vozReal.lang;
    } else {
      const idiomas = {
        helena: "es-ES",
        laura: "es-ES",
        sabina: "es-MX",
        "google-es": "es-ES",
        "google-us": "es-US",
      };

      voz.lang =
        idiomas[vozSeleccionada] || "es-ES";
    }

    voz.rate = 0.94;
    voz.pitch = 1.08;
    voz.volume = 1;

    window.speechSynthesis.speak(voz);
  }

  // ============================================================
  // CAMBIAR VOZ
  // ============================================================

  function cambiarVoz(event) {
    setVozSeleccionada(event.target.value);
  }

  // ============================================================
  // IDIOMA RECONOCIMIENTO
  // ============================================================

  function obtenerIdiomaReconocimiento() {
    const idiomas = {
      helena: "es-ES",
      laura: "es-ES",
      sabina: "es-MX",
      "google-es": "es-ES",
      "google-us": "es-US",
    };

    return (
      idiomas[vozSeleccionada] || "es-ES"
    );
  }

  // ============================================================
  // AGREGAR AL HISTORIAL
  // ============================================================

  function agregarConversacion(pregunta, respuestaZora) {
    setHistorial((historialActual) => [
      ...historialActual,
      {
        usuario: pregunta,
        zora: respuestaZora,
      },
    ]);
  }

  // ============================================================
  // ACTIVAR VOZ
  // ============================================================

  function activarVoz() {
    const SpeechRecognition =
      window.SpeechRecognition ||
      window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      const mensaje =
        "El reconocimiento de voz no está disponible en este navegador.";

      setRespuesta(mensaje);
      hablar(mensaje);

      return;
    }

    if (escuchando) {
      reconocimientoRef.current?.stop();
      setEscuchando(false);

      return;
    }

    const reconocimiento =
      new SpeechRecognition();

    reconocimiento.lang =
      obtenerIdiomaReconocimiento();

    reconocimiento.continuous = false;
    reconocimiento.interimResults = false;
    reconocimiento.maxAlternatives = 1;

    reconocimiento.onstart = () => {
      setEscuchando(true);
      setRespuesta("");
      setProcesando(false);
    };

    reconocimiento.onresult = (event) => {
      const texto =
        event.results[0][0].transcript.trim();

      if (!texto) {
        return;
      }

      setConsulta(texto);

      /*
       * ZORA espera 2 segundos después de terminar
       * de escuchar antes de enviar la consulta.
       */

      if (temporizadorConsultaRef.current) {
        clearTimeout(
          temporizadorConsultaRef.current
        );
      }

      temporizadorConsultaRef.current =
        setTimeout(() => {
          analizar(texto);
        }, 2000);
    };

    reconocimiento.onerror = (event) => {
      console.error(
        "Error de reconocimiento:",
        event
      );

      setEscuchando(false);

      const mensaje =
        "No se pudo utilizar el micrófono. Verifica los permisos del navegador.";

      setRespuesta(mensaje);
      hablar(mensaje);
    };

    reconocimiento.onend = () => {
      setEscuchando(false);
    };

    reconocimientoRef.current =
      reconocimiento;

    try {
      reconocimiento.start();
    } catch (error) {
      console.error(
        "No se pudo iniciar el reconocimiento:",
        error
      );

      setEscuchando(false);
    }
  }

  // ============================================================
  // CONSULTAR ZORA
  // ============================================================

  const analizar = useCallback(
    async (textoConsulta = consulta) => {
      const texto =
        textoConsulta.trim();

      if (!texto) {
        const mensaje =
          "Escribe una consulta para que ZORA pueda ayudarte.";

        setRespuesta(mensaje);
        hablar(mensaje);

        return;
      }

      setProcesando(true);

      try {
        const response =
          await fetch(
            `${API}/zora/consulta`,
            {
              method: "POST",

              headers: {
                "Content-Type":
                  "application/json",
              },

              body: JSON.stringify({
                consulta: texto,
              }),
            }
          );

        if (!response.ok) {
          throw new Error(
            "Error en la respuesta del servidor"
          );
        }

        const data =
          await response.json();

        const textoRespuesta =
          data.respuesta ||
          "ZORA no pudo generar una respuesta.";

        setRespuesta(
          textoRespuesta
        );

        agregarConversacion(
          texto,
          textoRespuesta
        );

        hablar(textoRespuesta);

      } catch (error) {
        console.error(
          "Error conectando con ZORA:",
          error
        );

        const mensaje =
          "No fue posible conectar con el sistema FiberCRM.";

        setRespuesta(mensaje);

        agregarConversacion(
          texto,
          mensaje
        );

        hablar(mensaje);

      } finally {
        setProcesando(false);
      }
    },
    [
      consulta,
      vozSeleccionada,
      vocesDisponibles,
    ]
  );

  // ============================================================
  // LIMPIAR TEMPORIZADOR
  // ============================================================

  useEffect(() => {
    return () => {
      if (
        temporizadorConsultaRef.current
      ) {
        clearTimeout(
          temporizadorConsultaRef.current
        );
      }

      reconocimientoRef.current?.stop();

      if (
        "speechSynthesis" in window
      ) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // ============================================================
  // REINICIAR CONVERSACIÓN
  // ============================================================

  async function reiniciarConversacion() {
    try {
      await fetch(
        `${API}/zora/reset`,
        {
          method: "POST",
        }
      );
    } catch (error) {
      console.error(
        "No fue posible reiniciar ZORA:",
        error
      );
    }

    setConsulta("");
    setRespuesta("");
    setHistorial([]);
    setProcesando(false);

    if (
      "speechSynthesis" in window
    ) {
      window.speechSynthesis.cancel();
    }
  }

  // ============================================================
  // TEXTO DE ESTADO
  // ============================================================

  function obtenerEstadoZora() {
    if (escuchando) {
      return "ESCUCHANDO";
    }

    if (procesando) {
      return "ANALIZANDO";
    }

    return "ONLINE";
  }

  return (
    <div className="ia-page">

      {/* ======================================================
          ENCABEZADO
      ====================================================== */}

      <div className="page-header ia-header">

        <div>
          <div className="page-kicker">
            FIBERCRM / INTELLIGENCE
          </div>

          <h1>ZORA</h1>

          <p>
            Inteligencia artificial para análisis comercial
          </p>
        </div>

      </div>


      {/* ======================================================
          INDICADORES
      ====================================================== */}

      <div className="cards-grid ia-cards">

        <div className="metric-card ia-metric cyan">

          <div className="metric-top">

            <span className="metric-label">
              SISTEMA
            </span>

            <span className="metric-node"></span>

          </div>

          <strong className="metric-value">
            {obtenerEstadoZora()}
          </strong>

        </div>


        <div className="metric-card ia-metric violet">

          <div className="metric-top">

            <span className="metric-label">
              MOTOR IA
            </span>

            <span className="metric-node"></span>

          </div>

          <strong className="metric-value">
            READY
          </strong>

        </div>


        <div className="metric-card ia-metric mint">

          <div className="metric-top">

            <span className="metric-label">
              DATOS
            </span>

            <span className="metric-node"></span>

          </div>

          <strong className="metric-value">
            CRM
          </strong>

        </div>


        <div className="metric-card ia-metric gold">

          <div className="metric-top">

            <span className="metric-label">
              MEMORIA
            </span>

            <span className="metric-node"></span>

          </div>

          <strong className="metric-value">
            {historial.length}
          </strong>

        </div>

      </div>


      {/* ======================================================
          PANEL PRINCIPAL ZORA
      ====================================================== */}

      <div className="panel-card ia-main-panel">

        <div className="ia-panel-header">

          <div>

            <span className="panel-kicker">
              FIBERCRM / ZORA ENGINE
            </span>

            <h2>
              ZORA - Asistente inteligente
            </h2>

            <p>
              Consulta información comercial y conversa
              con los datos reales de FiberCRM.
            </p>

          </div>


          {/* ==================================================
              CONTROLES
          ================================================== */}

          <div className="ia-controls">

            <select
              value={vozSeleccionada}
              onChange={cambiarVoz}
              className={`ia-voice-select ${vozSeleccionada}`}
              title="Seleccionar voz de ZORA"
            >

              <option value="helena">
                🇪🇸 Helena
              </option>

              <option value="laura">
                🇪🇸 Laura
              </option>

              <option value="sabina">
                🇲🇽 Sabina
              </option>

              <option value="google-es">
                🌐 Google Español
              </option>

              <option value="google-us">
                🇺🇸 Google Español US
              </option>

            </select>


            <div
              className={`ia-core-ball ${vozSeleccionada} ${
                escuchando
                  ? "listening"
                  : ""
              } ${
                procesando
                  ? "processing"
                  : ""
              }`}
              title="ZORA"
            >

              <span>
                ✦
              </span>

            </div>

          </div>

        </div>


        {/* ====================================================
            CONSULTA
        ==================================================== */}

        <div className="ia-query-area">

          <label>
            CONSULTA
          </label>

          <textarea
            value={consulta}
            onChange={(e) =>
              setConsulta(
                e.target.value
              )
            }
            placeholder="Ejemplo: ¿Cuáles son las cotizaciones pendientes de aprobación?"
            rows="5"
            className="form-control ia-textarea"
          />


          <div className="form-actions">

            <button
              onClick={activarVoz}
              className="secondary-button ia-voice-button"
              type="button"
            >

              {escuchando
                ? "⏹ Detener"
                : "🎤 Hablar"}

            </button>


            <button
              onClick={() =>
                analizar()
              }
              className="primary-button ia-primary-button"
              type="button"
              disabled={procesando}
            >

              {procesando
                ? "ZORA ANALIZANDO..."
                : "ZORA ANALITIC"}

            </button>


            <button
              onClick={reiniciarConversacion}
              className="secondary-button"
              type="button"
              disabled={
                procesando ||
                escuchando
              }
            >
              ↻ Nueva conversación
            </button>

          </div>

        </div>


        {/* ====================================================
            RESPUESTA
        ==================================================== */}

        {respuesta && (

          <div className="ia-response">

            <div className="ia-response-header">

              <span className="panel-kicker">
                ZORA RESPONSE
              </span>

              <span className="ia-status">
                ● {procesando
                  ? "ANALIZANDO"
                  : "PROCESADO"}
              </span>

            </div>


            <div className="ia-response-content">
              {respuesta}
            </div>

          </div>

        )}


        {/* ====================================================
            HISTORIAL
        ==================================================== */}

        {historial.length > 0 && (

          <div className="ia-history">

            <div className="ia-response-header">

              <span className="panel-kicker">
                CONVERSACIÓN
              </span>

              <span className="ia-status">
                ● {historial.length} CONSULTAS
              </span>

            </div>


            <div className="ia-history-list">

              {historial.map(
                (item, index) => (

                  <div
                    className="ia-history-item"
                    key={index}
                  >

                    <div className="ia-history-user">

                      <span>
                        TÚ
                      </span>

                      <p>
                        {item.usuario}
                      </p>

                    </div>


                    <div className="ia-history-zora">

                      <span>
                        ZORA
                      </span>

                      <p>
                        {item.zora}
                      </p>

                    </div>

                  </div>

                )
              )}

            </div>

          </div>

        )}

      </div>


      {/* ======================================================
          CAPACIDADES
      ====================================================== */}

      <div className="panel-card ia-capabilities-panel">

        <div className="table-toolbar">

          <div>

            <span className="panel-kicker">
              ZORA INTELLIGENCE MODULE
            </span>

            <h2>
              Capacidades del sistema
            </h2>

          </div>

        </div>


        <div className="ia-capabilities">

          <div className="ia-capability">

            <span className="ia-capability-icon">
              ◇
            </span>

            <div>

              <strong>
                Análisis de clientes
              </strong>

              <span>
                Consulta clientes, estados,
                ciudades y datos comerciales.
              </span>

            </div>

          </div>


          <div className="ia-capability">

            <span className="ia-capability-icon">
              ◇
            </span>

            <div>

              <strong>
                Análisis de cotizaciones
              </strong>

              <span>
                Consulta valores, estados,
                pendientes, aprobadas y perdidas.
              </span>

            </div>

          </div>


          <div className="ia-capability">

            <span className="ia-capability-icon">
              ◇
            </span>

            <div>

              <strong>
                Análisis de ventas
              </strong>

              <span>
                Consulta cantidades, valores
                y ventas de mayor importe.
              </span>

            </div>

          </div>


          <div className="ia-capability">

            <span className="ia-capability-icon">
              ◇
            </span>

            <div>

              <strong>
                Seguimiento de entregas
              </strong>

              <span>
                Consulta entregas pendientes,
                realizadas y por cliente.
              </span>

            </div>

          </div>


          <div className="ia-capability">

            <span className="ia-capability-icon">
              ◇
            </span>

            <div>

              <strong>
                Memoria conversacional
              </strong>

              <span>
                ZORA puede utilizar el contexto
                de las preguntas anteriores.
              </span>

            </div>

          </div>


          <div className="ia-capability">

            <span className="ia-capability-icon">
              ◇
            </span>

            <div>

              <strong>
                Consulta por voz
              </strong>

              <span>
                Habla con ZORA y recibe la
                respuesta automáticamente.
              </span>

            </div>

          </div>

        </div>

      </div>

    </div>
  );
}

export default IA;