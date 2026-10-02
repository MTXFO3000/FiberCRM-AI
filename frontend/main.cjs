const {
  app,
  BrowserWindow,
  dialog,
} = require("electron");

const {
  autoUpdater,
} = require("electron-updater");

const {
  spawn,
  execSync,
} = require("child_process");

const path = require("path");
const fs = require("fs");
const http = require("http");

let mainWindow = null;
let viteProcess = null;
let backendProcess = null;

const FRONTEND_PORT = 5173;
const BACKEND_PORT = 8000;

const FRONTEND_URL =
  `http://127.0.0.1:${FRONTEND_PORT}`;

const BACKEND_URL =
  `http://127.0.0.1:${BACKEND_PORT}`;


/* ============================================================
   SERVIDOR
============================================================ */

function servidorDisponible(url) {
  return new Promise((resolve) => {
    const request = http.get(
      url,
      (response) => {
        response.resume();
        resolve(true);
      }
    );

    request.on("error", () => {
      resolve(false);
    });

    request.setTimeout(
      1000,
      () => {
        request.destroy();
        resolve(false);
      }
    );
  });
}


function esperarServidor(
  url,
  intentos = 60,
  intervalo = 500
) {
  return new Promise(
    (resolve, reject) => {
      let contador = 0;

      async function revisar() {
        contador++;

        const disponible =
          await servidorDisponible(
            url
          );

        if (disponible) {
          resolve(true);
          return;
        }

        if (contador >= intentos) {
          reject(
            new Error(
              `Tiempo agotado esperando: ${url}`
            )
          );

          return;
        }

        setTimeout(
          revisar,
          intervalo
        );
      }

      revisar();
    }
  );
}


/* ============================================================
   BACKEND
============================================================ */

async function iniciarBackend() {
  if (
    await servidorDisponible(
      BACKEND_URL
    )
  ) {
    console.log(
      "FastAPI ya está funcionando. Se reutilizará el servidor existente."
    );

    return;
  }

  console.log(
    app.isPackaged
      ? "Iniciando backend empaquetado..."
      : "Iniciando FastAPI..."
  );

  if (app.isPackaged) {
    const backendExe =
      path.join(
        process.resourcesPath,
        "backend",
        "fibercrm-backend.exe"
      );

    if (
      !fs.existsSync(
        backendExe
      )
    ) {
      throw new Error(
        `No se encontró el backend empaquetado:\n${backendExe}`
      );
    }

    backendProcess = spawn(
      backendExe,
      [],
      {
        cwd: path.dirname(
          backendExe
        ),
        windowsHide: true,
        shell: false,
      }
    );
  } else {
    const backendPath =
      path.join(
        __dirname,
        "..",
        "backend"
      );

    if (
      !fs.existsSync(
        backendPath
      )
    ) {
      throw new Error(
        `No se encontró el backend:\n${backendPath}`
      );
    }

    backendProcess = spawn(
      "python",
      [
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        String(BACKEND_PORT),
      ],
      {
        cwd: backendPath,
        windowsHide: true,
        shell: false,
      }
    );
  }

  backendProcess.stdout?.on(
    "data",
    (data) => {
      console.log(
        `[BACKEND] ${data}`
      );
    }
  );

  backendProcess.stderr?.on(
    "data",
    (data) => {
      console.log(
        `[BACKEND] ${data}`
      );
    }
  );

  backendProcess.on(
    "error",
    (error) => {
      console.error(
        "Error iniciando backend:",
        error
      );
    }
  );

  backendProcess.on(
    "exit",
    (
      codigo,
      senal
    ) => {
      console.log(
        `Backend terminó. Código: ${codigo}, señal: ${senal}`
      );
    }
  );

  await esperarServidor(
    BACKEND_URL
  );

  console.log(
    "Backend disponible."
  );
}


/* ============================================================
   VITE - DESARROLLO
============================================================ */

async function iniciarVite() {
  const frontendPath =
    __dirname;

  if (
    await servidorDisponible(
      FRONTEND_URL
    )
  ) {
    console.log(
      "Vite ya está funcionando. Se reutilizará el servidor existente."
    );

    return;
  }

  console.log(
    "Iniciando Vite..."
  );

  if (
    process.platform ===
    "win32"
  ) {
    viteProcess = spawn(
      "cmd.exe",
      [
        "/d",
        "/s",
        "/c",
        "npm run dev -- --host 127.0.0.1 --port 5173",
      ],
      {
        cwd: frontendPath,
        windowsHide: true,
        shell: false,
      }
    );
  } else {
    viteProcess = spawn(
      "npm",
      [
        "run",
        "dev",
        "--",
        "--host",
        "127.0.0.1",
        "--port",
        String(FRONTEND_PORT),
      ],
      {
        cwd: frontendPath,
        windowsHide: true,
        shell: false,
      }
    );
  }

  viteProcess.stdout?.on(
    "data",
    (data) => {
      console.log(
        `[VITE] ${data}`
      );
    }
  );

  viteProcess.stderr?.on(
    "data",
    (data) => {
      console.log(
        `[VITE] ${data}`
      );
    }
  );

  viteProcess.on(
    "error",
    (error) => {
      console.error(
        "Error iniciando Vite:",
        error
      );
    }
  );

  viteProcess.on(
    "exit",
    (
      codigo,
      senal
    ) => {
      console.log(
        `Vite terminó. Código: ${codigo}, señal: ${senal}`
      );
    }
  );

  await esperarServidor(
    FRONTEND_URL
  );

  console.log(
    "Vite disponible."
  );
}


/* ============================================================
   ACTUALIZACIONES AUTOMÁTICAS
============================================================ */

function configurarActualizaciones() {
  if (!app.isPackaged) {
    console.log(
      "Actualizaciones desactivadas en modo desarrollo."
    );

    return;
  }

  console.log(
    "Configurando actualizaciones automáticas..."
  );

  autoUpdater.autoDownload = true;
  autoUpdater.autoInstallOnAppQuit = true;

  autoUpdater.on(
    "checking-for-update",
    () => {
      console.log(
        "Buscando actualizaciones de FiberCRM AI..."
      );
    }
  );

  autoUpdater.on(
    "update-available",
    (info) => {
      console.log(
        `Actualización disponible: ${info.version}`
      );

      dialog.showMessageBox({
        type: "info",
        title:
          "Actualización de FiberCRM AI",
        message:
          `Hay una nueva versión disponible: ${info.version}`,
        detail:
          "FiberCRM AI comenzará a descargar la actualización automáticamente.",
        buttons: [
          "Entendido",
        ],
      });
    }
  );

  autoUpdater.on(
    "update-not-available",
    (info) => {
      console.log(
        `FiberCRM AI ya está actualizado. Versión actual: ${info?.version || "desconocida"}`
      );
    }
  );

  autoUpdater.on(
    "download-progress",
    (progress) => {
      console.log(
        `Descargando actualización: ${progress.percent.toFixed(1)}%`
      );
    }
  );

  autoUpdater.on(
    "update-downloaded",
    async () => {
      console.log(
        "Actualización descargada y lista para instalar."
      );

      const resultado =
        await dialog.showMessageBox({
          type: "info",
          title:
            "Actualización lista",
          message:
            "La nueva versión de FiberCRM AI ya está descargada.",
          detail:
            "Puedes instalarla ahora o continuar trabajando y actualizar al cerrar la aplicación.",
          buttons: [
            "Actualizar ahora",
            "Más tarde",
          ],
          defaultId: 0,
          cancelId: 1,
        });

      if (
        resultado.response === 0
      ) {
        setTimeout(
          () => {
            autoUpdater.quitAndInstall(
              false,
              true
            );
          },
          300
        );
      }
    }
  );

  autoUpdater.on(
    "error",
    (error) => {
      console.error(
        "ERROR DEL ACTUALIZADOR:",
        error
      );
    }
  );

  setTimeout(
    () => {
      autoUpdater.checkForUpdatesAndNotify();
    },
    5000
  );
}


/* ============================================================
   CERRAR PROCESOS
============================================================ */

function detenerProceso(
  proceso
) {
  if (
    !proceso ||
    !proceso.pid
  ) {
    return;
  }

  try {
    if (
      process.platform ===
      "win32"
    ) {
      execSync(
        `taskkill /pid ${proceso.pid} /T /F`,
        {
          stdio: "ignore",
        }
      );
    } else {
      proceso.kill(
        "SIGTERM"
      );
    }
  } catch {
    console.log(
      "El proceso ya estaba cerrado."
    );
  }
}


/* ============================================================
   VENTANA PRINCIPAL
============================================================ */

async function crearVentana() {
  mainWindow =
    new BrowserWindow({
      width: 1500,
      height: 950,
      minWidth: 1100,
      minHeight: 700,
      show: false,
      backgroundColor:
        "#edf1f5",
      title:
        "FiberCRM AI",
      webPreferences: {
        contextIsolation: true,
        nodeIntegration: false,
      },
    });

  mainWindow.once(
    "ready-to-show",
    () => {
      mainWindow.show();
    }
  );

  mainWindow.on(
    "closed",
    () => {
      mainWindow = null;
    }
  );

  await iniciarBackend();

  if (!app.isPackaged) {
    await iniciarVite();

    await mainWindow.loadURL(
      FRONTEND_URL
    );

    return;
  }

  const indexPath =
    path.join(
      app.getAppPath(),
      "dist",
      "index.html"
    );

  if (
    !fs.existsSync(
      indexPath
    )
  ) {
    throw new Error(
      `No se encontró la interfaz de FiberCRM AI:\n${indexPath}`
    );
  }

  await mainWindow.loadFile(
    indexPath
  );
}


/* ============================================================
   INICIO DE ELECTRON
============================================================ */

app.whenReady().then(
  async () => {
    try {
      await crearVentana();

      configurarActualizaciones();

      app.on(
        "activate",
        async () => {
          if (
            BrowserWindow
              .getAllWindows()
              .length === 0
          ) {
            await crearVentana();
          }
        }
      );
    } catch (error) {
      console.error(
        "ERROR INICIANDO FIBERCRM AI:",
        error
      );

      dialog.showErrorBox(
        "FiberCRM AI",
        `No se pudo iniciar la aplicación.\n\n${error.message}`
      );

      app.quit();
    }
  }
);


/* ============================================================
   CIERRE DE LA APLICACIÓN
============================================================ */

app.on(
  "window-all-closed",
  () => {
    detenerProceso(
      viteProcess
    );

    detenerProceso(
      backendProcess
    );

    if (
      process.platform !== "darwin"
    ) {
      app.quit();
    }
  }
);


app.on(
  "before-quit",
  () => {
    detenerProceso(
      viteProcess
    );

    detenerProceso(
      backendProcess
    );
  }
);